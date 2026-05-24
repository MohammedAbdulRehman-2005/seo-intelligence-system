"""
Content prediction service.
Predicts WHEN and WHAT competitors will publish next.
Uses trained GradientBoosting + RandomForest models.
"""
import os, json, logging
import numpy as np
from datetime import datetime, date, timedelta
from typing import Optional

logger = logging.getLogger(__name__)
ML_MODELS_DIR = os.getenv("ML_MODELS_DIR", "/app/ml_models")

# Human-readable descriptions for each page type
PAGE_TYPE_DESCRIPTIONS = {
    'notification':      'Exam notification / registration opening announcement',
    'admit_card':        'Hall ticket / admit card download page',
    'result':            'Exam results and rank card page',
    'counselling':       'Counselling schedule and web options page',
    'cutoff':            'College-wise cutoff marks page',
    'college_predictor': 'College predictor / rank vs college tool',
    'syllabus':          'Syllabus and exam pattern page',
    'mock_test':         'Mock test / practice test series page',
    'general':           'General exam information hub page',
}

# What WE should do when competitor is about to update each page type
OUR_RESPONSE_STRATEGY = {
    'result': {
        'action': 'Publish result page NOW — 7-14 days before competitor',
        'content_angle': 'Include rank predictor tool + topper interviews + subject-wise analysis',
        'urgency': 'CRITICAL',
        'days_ahead': 14,
    },
    'counselling': {
        'action': 'Launch counselling guide before competitor refreshes',
        'content_angle': 'Web options walkthrough + college comparison table + cutoff trends',
        'urgency': 'CRITICAL',
        'days_ahead': 17,
    },
    'college_predictor': {
        'action': 'Deploy interactive college predictor tool',
        'content_angle': 'ML-based rank vs college predictor with branch-wise data',
        'urgency': 'HIGH',
        'days_ahead': 12,
    },
    'admit_card': {
        'action': 'Publish admit card guide before competitor',
        'content_angle': 'Step-by-step download guide + exam centre list + instructions',
        'urgency': 'HIGH',
        'days_ahead': 10,
    },
    'cutoff': {
        'action': 'Publish cutoff analysis ahead of competitor',
        'content_angle': 'Category-wise cutoff table + trend chart + college comparison',
        'urgency': 'HIGH',
        'days_ahead': 10,
    },
    'notification': {
        'action': 'Publish notification article first',
        'content_angle': 'Key dates table + eligibility + application fee + step-by-step process',
        'urgency': 'MEDIUM',
        'days_ahead': 7,
    },
    'syllabus': {
        'action': 'Update syllabus page with 2026 changes',
        'content_angle': 'Chapter-wise weightage + PDF download + comparison with previous year',
        'urgency': 'MEDIUM',
        'days_ahead': 21,
    },
    'mock_test': {
        'action': 'Launch mock test series before exam season',
        'content_angle': 'Full-length practice tests + previous year papers + solutions',
        'urgency': 'MEDIUM',
        'days_ahead': 30,
    },
    'general': {
        'action': 'Refresh main exam hub page',
        'content_angle': 'Update all dates, add new sections, improve schema markup',
        'urgency': 'LOW',
        'days_ahead': 7,
    },
}


class ContentPredictionService:

    def __init__(self):
        import joblib
        self.models = {}
        self.scalers = {}
        self.encoders = {}
        self.meta = {}
        self._load()

    def _load(self):
        import joblib

        model_files = {
            'next_update': 'next_update_date_model.pkl',
            'next_update_scaler': 'next_update_date_scaler.pkl',
            'next_update_domain_enc': 'next_update_domain_encoder.pkl',
            'next_update_page_enc': 'next_update_page_encoder.pkl',
            'topic': 'content_topic_model.pkl',
            'topic_scaler': 'content_topic_scaler.pkl',
            'topic_domain_enc': 'content_topic_domain_encoder.pkl',
            'topic_page_enc': 'content_topic_page_encoder.pkl',
        }

        for key, filename in model_files.items():
            path = os.path.join(ML_MODELS_DIR, filename)
            if os.path.exists(path):
                try:
                    self.models[key] = joblib.load(path)
                    logger.info(f"Loaded {filename}")
                except Exception as e:
                    logger.warning(f"Failed to load {filename}: {e}")

        # Load metadata
        for meta_file in ['next_update_meta.json', 'content_topic_meta.json']:
            path = os.path.join(ML_MODELS_DIR, meta_file)
            if os.path.exists(path):
                with open(path) as f:
                    self.meta[meta_file] = json.load(f)

    def _encode_domain(self, domain: str, encoder_key: str) -> int:
        enc = self.models.get(encoder_key)
        if enc is None:
            return 0
        try:
            return int(enc.transform([domain])[0])
        except Exception:
            # Unknown domain — use index 0
            return 0

    def _encode_page_type(self, page_type: str, encoder_key: str) -> int:
        enc = self.models.get(encoder_key)
        if enc is None:
            return 0
        try:
            return int(enc.transform([page_type])[0])
        except Exception:
            return 0

    def predict_next_update_days(
        self,
        domain: str,
        current_month: int,
        prophet_yhat: float = 0.0,
    ) -> dict:
        """
        Predict how many days until competitor next updates content.
        Uses GradientBoosting model trained on crawl + exam calendar data.
        """
        model = self.models.get('next_update')
        scaler = self.models.get('next_update_scaler')

        if model is None or scaler is None:
            return self._fallback_update_days(domain, current_month)

        # Get competitor structural data
        comp_data = self._get_competitor_features(domain)

        domain_enc = self._encode_domain(domain, 'next_update_domain_enc')

        # We don't know page type yet — predict for most likely type
        predicted_topic = self.predict_next_content_topic(domain, current_month)
        page_type = predicted_topic.get('page_type', 'general')
        page_type_enc = self._encode_page_type(page_type, 'next_update_page_enc')

        features = np.array([[
            domain_enc,
            page_type_enc,
            current_month,
            comp_data['word_count'],
            comp_data['h2_count'],
            comp_data['table_count'],
            comp_data['link_count'],
            comp_data['faq_schema'],
        ]], dtype=float)

        try:
            features_scaled = scaler.transform(features)
            days_predicted = float(model.predict(features_scaled)[0])
            days_predicted = max(1, int(days_predicted))

            # Prophet signal adjustment: high yhat = competitor more active = sooner
            if prophet_yhat > 0.5:
                days_predicted = max(1, int(days_predicted * 0.7))
            elif prophet_yhat < 0.1:
                days_predicted = int(days_predicted * 1.4)

            meta = self.meta.get('next_update_meta.json', {})
            mae_days = meta.get('mae_days', 7)

            target_date = date.today() + timedelta(days=days_predicted)

            return {
                'days_until_update': days_predicted,
                'predicted_date': str(target_date),
                'predicted_date_formatted': target_date.strftime('%B %d, %Y'),
                'confidence_window_days': int(mae_days),
                'earliest_date': str(target_date - timedelta(days=int(mae_days))),
                'latest_date': str(target_date + timedelta(days=int(mae_days))),
                'model_used': True,
                'page_type': page_type,
            }

        except Exception as e:
            logger.error(f"next_update prediction failed: {e}")
            return self._fallback_update_days(domain, current_month)

    def predict_next_content_topic(
        self,
        domain: str,
        current_month: int,
    ) -> dict:
        """
        Predict what content type the competitor will publish next.
        Uses RandomForest classifier.
        """
        model = self.models.get('topic')
        scaler = self.models.get('topic_scaler')
        page_encoder = self.models.get('topic_page_enc')

        if model is None or scaler is None or page_encoder is None:
            return self._fallback_topic(domain, current_month)

        comp_data = self._get_competitor_features(domain)
        domain_enc = self._encode_domain(domain, 'topic_domain_enc')

        features = np.array([[
            domain_enc,
            current_month,
            comp_data['word_count'],
            comp_data['table_count'],
            comp_data['faq_schema'],
        ]], dtype=float)

        try:
            features_scaled = scaler.transform(features)

            # Get probability distribution over all page types
            proba = model.predict_proba(features_scaled)[0]
            classes = page_encoder.classes_

            # Build ranked predictions
            ranked = sorted(
                zip(classes, proba),
                key=lambda x: x[1],
                reverse=True
            )

            top_type = ranked[0][0]
            top_prob = float(ranked[0][1])

            # Top 3 predictions
            top3 = [
                {
                    'page_type': pt,
                    'probability': round(float(p), 3),
                    'description': PAGE_TYPE_DESCRIPTIONS.get(pt, pt),
                }
                for pt, p in ranked[:3]
            ]

            return {
                'page_type': top_type,
                'probability': round(top_prob, 3),
                'description': PAGE_TYPE_DESCRIPTIONS.get(top_type, top_type),
                'top3_predictions': top3,
                'model_used': True,
            }

        except Exception as e:
            logger.error(f"Topic prediction failed: {e}")
            return self._fallback_topic(domain, current_month)

    def generate_action_plan(
        self,
        domain: str,
        current_month: int,
        prophet_yhat: float,
        update_prediction: dict,
        topic_prediction: dict,
    ) -> dict:
        """
        Generate specific actionable recommendations for our company.
        Based on: predicted topic + days until update + prophet signal.
        """
        page_type = topic_prediction.get('page_type', 'general')
        days_until = update_prediction.get('days_until_update', 14)
        predicted_date = update_prediction.get('predicted_date_formatted', 'Unknown')
        strategy = OUR_RESPONSE_STRATEGY.get(page_type, OUR_RESPONSE_STRATEGY['general'])

        days_ahead = strategy['days_ahead']
        our_publish_date = date.today() + timedelta(
            days=max(1, days_until - days_ahead)
        )

        # Urgency override if very few days left
        urgency = strategy['urgency']
        if days_until <= 5:
            urgency = 'CRITICAL'
        elif days_until <= 14 and urgency == 'MEDIUM':
            urgency = 'HIGH'

        # Build specific content recommendations
        top3 = topic_prediction.get('top3_predictions', [])
        content_recommendations = []
        for pred in top3:
            pt = pred['page_type']
            st = OUR_RESPONSE_STRATEGY.get(pt, {})
            content_recommendations.append({
                'page_type': pt,
                'probability': pred['probability'],
                'content_angle': st.get('content_angle', ''),
                'description': pred['description'],
            })

        return {
            'urgency': urgency,
            'primary_action': strategy['action'],
            'content_angle': strategy['content_angle'],
            'our_publish_by': str(our_publish_date),
            'our_publish_by_formatted': our_publish_date.strftime('%B %d, %Y'),
            'days_advantage': days_ahead,
            'competitor_predicted_update': predicted_date,
            'competitor_predicted_topic': topic_prediction.get('description', ''),
            'content_recommendations': content_recommendations,
            'reasoning': self._build_reasoning(
                domain, page_type, days_until,
                prophet_yhat, current_month
            ),
        }

    def _build_reasoning(
        self,
        domain: str,
        page_type: str,
        days_until: int,
        prophet_yhat: float,
        month: int,
    ) -> str:
        """
        Build a specific, data-driven reasoning string.
        Every sentence references actual data — no generic text.
        """
        month_name = datetime(2026, month, 1).strftime('%B')
        type_desc = PAGE_TYPE_DESCRIPTIONS.get(page_type, page_type)

        parts = []

        # Prophet signal
        if prophet_yhat > 0.8:
            parts.append(
                f"Prophet model forecasts peak traffic index of "
                f"{prophet_yhat:.3f} for {domain} in {month_name}"
            )
        elif prophet_yhat > 0.3:
            parts.append(
                f"Prophet model shows moderate traffic index "
                f"{prophet_yhat:.3f} — {domain} is in active season"
            )
        else:
            parts.append(
                f"Prophet index {prophet_yhat:.3f} indicates low traffic "
                f"— {domain} may delay update"
            )

        # Update timing
        parts.append(
            f"Content prediction model estimates {domain} will update "
            f"their {type_desc} within {days_until} days"
        )

        # Exam calendar context
        EXAM_CONTEXT = {
            (4, 5, 6): "TG EAPCET exam results and counselling season drives maximum competitor activity",
            (3,):      "Pre-exam surge — competitors refresh notification and admit card pages",
            (1, 2):    "Notification season — registration content gets heavy updates",
            (7, 8, 9): "Post-counselling period — competitors update college allotment pages",
        }
        for months_tuple, context in EXAM_CONTEXT.items():
            if month in months_tuple:
                parts.append(context)
                break

        return '. '.join(parts) + '.'

    def _get_competitor_features(self, domain: str) -> dict:
        """Load competitor structural features from DB."""
        try:
            from sqlalchemy.orm import sessionmaker
            from sqlalchemy import create_engine, text as sa_text

            DATABASE_URL = os.getenv('DATABASE_URL',
                'postgresql://seo_user:ADMIN@db:5432/seo_intelligence')
            DATABASE_URL = DATABASE_URL.replace('postgresql+asyncpg://', 'postgresql://')
            eng = create_engine(DATABASE_URL)
            with eng.connect() as conn:
                row = conn.execute(sa_text("""
                    SELECT word_count, h2_count, table_count, link_count, faq_schema
                    FROM competitors WHERE name = :domain LIMIT 1
                """), {'domain': domain}).fetchone()
                if row:
                    return {
                        'word_count': row[0] or 0,
                        'h2_count': row[1] or 0,
                        'table_count': row[2] or 0,
                        'link_count': row[3] or 0,
                        'faq_schema': 1 if row[4] else 0,
                    }
        except Exception as e:
            logger.warning(f"DB lookup failed for {domain}: {e}")

        # Fallback defaults
        return {'word_count': 5000, 'h2_count': 15,
                'table_count': 10, 'link_count': 300, 'faq_schema': 1}

    def _fallback_update_days(self, domain: str, month: int) -> dict:
        """Fallback when model not loaded."""
        PATTERNS = {
            'careers360.com': [3,4,5,6,9,10,11],
            'shiksha.com': list(range(1,13)),
            'collegedunia.com': [4,5,6,10,11],
            'testbook.com': [3,4,5],
        }
        active = month in PATTERNS.get(domain, [4,5,6])
        days = 10 if active else 35
        target = date.today() + timedelta(days=days)
        return {
            'days_until_update': days,
            'predicted_date': str(target),
            'predicted_date_formatted': target.strftime('%B %d, %Y'),
            'confidence_window_days': 7,
            'earliest_date': str(target - timedelta(days=7)),
            'latest_date': str(target + timedelta(days=7)),
            'model_used': False,
            'page_type': 'general',
        }

    def _fallback_topic(self, domain: str, month: int) -> dict:
        """Fallback topic prediction based on exam calendar."""
        MONTH_TOPICS = {
            1: 'notification', 2: 'notification', 3: 'admit_card',
            4: 'admit_card', 5: 'result', 6: 'counselling',
            7: 'counselling', 8: 'cutoff', 9: 'cutoff',
            10: 'syllabus', 11: 'syllabus', 12: 'general',
        }
        pt = MONTH_TOPICS.get(month, 'general')
        return {
            'page_type': pt,
            'probability': 0.6,
            'description': PAGE_TYPE_DESCRIPTIONS.get(pt, pt),
            'top3_predictions': [
                {'page_type': pt, 'probability': 0.6,
                 'description': PAGE_TYPE_DESCRIPTIONS.get(pt, pt)},
            ],
            'model_used': False,
        }


# Singleton
_service = None

def get_content_prediction_service() -> ContentPredictionService:
    global _service
    if _service is None:
        _service = ContentPredictionService()
    return _service
