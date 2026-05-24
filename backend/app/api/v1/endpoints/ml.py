import os
from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException

from app.api import deps
from app.ml.model_registry import registry
from app.tasks.ml_tasks import retrain_model

router = APIRouter()


@router.get("/debug")
async def ml_debug():
    import os, glob
    from app.ml.inference.predictor import MODELS_DIR, get_predictor
    predictor = get_predictor()
    pkl_files = sorted(glob.glob(os.path.join(MODELS_DIR, '*.pkl')))
    return {
        "models_dir": MODELS_DIR,
        "dir_exists": os.path.exists(MODELS_DIR),
        "pkl_files": [os.path.basename(f) for f in pkl_files],
        "pkl_count": len(pkl_files),
        "load_status": predictor.status,
        "loaded_count": sum(1 for v in predictor.status.values() if v == 'loaded'),
    }

@router.get("/status")
async def get_ml_status() -> Any:
    """Lists status of real loaded pkl models from SEOPredictor."""
    from app.ml.inference.predictor import get_predictor
    predictor = get_predictor()

    display_models = {
        "behaviour_classifier": "behaviour",
        "probability_scorer":   "prob_model",
        "probability_scaler":   "prob_scaler",
        "revenue_forecaster":   "revenue",
        "strategic_scorer":     "strategic",
        "sarima_validator":     "sarima",
    }

    models_info = []
    for display_name, key in display_models.items():
        status = predictor.status.get(key, "not_found")
        models_info.append({
            "name": display_name,
            "loaded": status == "loaded",
            "has_real_model": status == "loaded",
            "status": status,
            "trained_at": None,
        })

    return models_info


@router.post("/retrain/{model_name}")
async def trigger_model_retrain(model_name: str) -> Any:
    """Trigger an async Celery execution dropping model generation logic to a background worker."""
    
    valid_names = ["prophet", "sarima", "behaviour", "probability", "revenue", "strategic"]
    if model_name not in valid_names:
        raise HTTPException(status_code=400, detail=f"Invalid model mapping '{model_name}'. Valid models: {valid_names}")
        
    # Queue the Celery task
    task = retrain_model.delay(model_name)
    
    return {
        "task_id": task.id,
        "status": "queued",
        "model_name": model_name
    }


@router.post("/retrain/all")
async def trigger_retrain_all() -> Any:
    """Queue retraining sequences distributing all 6 models synchronously."""
    valid_names = ["prophet", "sarima", "behaviour", "probability", "revenue", "strategic"]
    
    tasks = []
    for name in valid_names:
        task = retrain_model.delay(name)
        tasks.append({"model_name": name, "task_id": task.id})
        
    return {
        "status": "queued_all",
        "tasks": tasks
    }


@router.get("/task/{task_id}")
async def check_task_status(task_id: str) -> Any:
    """Extract standard task execution states tracking metadata dynamically."""
    from app.tasks.ml_tasks import celery_app
    
    res = celery_app.AsyncResult(task_id)
    return {
        "task_id": task_id,
        "status": res.status,
        "result": res.result if res.ready() else None
    }


@router.post("/reload")
async def reload_registry_models() -> Any:
    """Reloads standard pipeline mappings natively bridging memory hooks pulling fresh OS dumps."""
    try:
        registry.reload_all()
        return {"status": "success", "message": "All models fully reloaded into active memory."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to reload models: {str(e)}")


@router.get("/feature-importance/{model_name}")
async def get_model_feature_importance(model_name: str) -> Any:
    """Returns top dynamic ranking parameters explicitly calculating feature importance distributions."""
    
    try:
        model = registry.get_model(model_name)
    except ValueError:
        raise HTTPException(status_code=404, detail=f"Model {model_name} is not loaded.")
        
    # Example logic extracting Random Forest / XGBoost distributions safely
    # Behavior pipeline contains standard `classifier` mapped nested state arrays
    
    feature_importances = None
    
    if hasattr(model, "feature_importances_"):
        feature_importances = model.feature_importances_.tolist()
    elif hasattr(model, "named_steps") and 'classifier' in model.named_steps:
        clf = model.named_steps['classifier']
        if hasattr(clf, "feature_importances_"):
            feature_importances = clf.feature_importances_.tolist()
            
    if feature_importances is None:
        raise HTTPException(status_code=400, detail=f"Model {model_name} does not natively support feature_importances extraction.")
        
    return {
        "model_name": model_name,
        "feature_importance": feature_importances
    }
