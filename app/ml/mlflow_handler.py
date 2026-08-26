from typing import Optional, Dict, Any, List
import os
import json
import mlflow
import mlflow.xgboost
import mlflow.lightgbm
from datetime import datetime

from app.config import settings
from app.ml.baseline import BaselineEvaluator, BaselineComparison, TemporalSplitter


class MLflowTracker:
    """Manages MLflow experiment tracking and model registry."""
    
    def __init__(self, 
                 experiment_name: str = "demand-forecast",
                 tracking_uri: Optional[str] = None):
        self.experiment_name = experiment_name
        self.tracking_uri = tracking_uri or settings.mlflow_tracking_uri
        
        # Set up MLflow tracking
        mlflow.set_tracking_uri(self.tracking_uri)
        
        # Get or create experiment
        experiment = mlflow.get_experiment_by_name(self.experiment_name)
        if experiment is None:
            self.experiment_id = mlflow.create_experiment(self.experiment_name)
        else:
            self.experiment_id = experiment.experiment_id
        
        mlflow.set_experiment(self.experiment_name, experiment_id=self.experiment_id)
    
    def start_run(self, 
                  run_name: Optional[str] = None,
                  tags: Optional[Dict[str, Any]] = None) -> mlflow.run.Run:
        """Start a new MLflow run."""
        run = mlflow.start_run(
            run_name=run_name,
            tags=tags or {}
        )
        return run
    
    def log_params(self, params: Dict[str, Any]) -> None:
        """Log parameters to MLflow."""
        mlflow.log_params(params)
    
    def log_metrics(self, metrics: Dict[str, float], step: Optional[int] = None) -> None:
        """Log metrics to MLflow."""
        mlflow.log_metrics(metrics, step=step)
    
    def log_artifact(self, local_path: str, artifact_path: Optional[str] = None) -> None:
        """Log artifact to MLflow."""
        mlflow.log_artifact(local_path, artifact_path)
    
    def log_model(self, 
                  model, 
                  artifact_path: str,
                  model_name: Optional[str] = None,
                  flavor=None) -> str:
        """Log model to MLflow model registry."""
        if flavor is None:
            import xgboost as xgb
            if isinstance(model, xgb.Booster):
                flavor = "xgboost"
            else:
                import lightgbm as lgb
                if isinstance(model, lgb.Booster):
                    flavor = "lightgbm"
                else:
                    flavor = "sklearn"
        
        model_path = mlflow.xgboost.log_model(model, artifact_path) if "xgboost" in flavor else \
                     mlflow.lightgbm.log_model(model, artifact_path)
        
        if model_name:
            # Register model
            registered_model_name = model_name
            mlflow.register_model(
                model_path,
                registered_model_name
            )
        
        return model_path
    
    def get_experiment_info(self) -> Dict[str, Any]:
        """Get experiment information."""
        experiment = mlflow.get_experiment(self.experiment_id)
        return {
            "name": experiment.name,
            "experiment_id": experiment.experiment_id,
            "artifact_location": experiment.artifact_location,
            "creation_timestamp": experiment.creation_timestamp,
            "last_run_id": mlflow.last_active_run().info.run_id if mlflow.active_run() else None,
        }


class ModelRegistry:
    """Handles model versioning and registry operations."""
    
    def __init__(self, tracker: MLflowTracker):
        self.tracker = tracker
    
    def register_model_version(
        self,
        model_path: str,
        model_name: str,
        metrics: Dict[str, float],
        baseline_metrics: Optional[Dict[str, float]] = None,
        stage: str = "Production",
    ) -> str:
        """Register a new model version with optional promotion to production."""
        register_response = mlflow.register_model(
            f"runs:/{mlflow.active_run().info.run_id}/{model_name}",
            model_name
        )
        
        version = register_response.version
        
        # Set stage based on comparison with baseline
        if baseline_metrics:
            # Promote to Production if WAPE is better than baseline
            baseline_wape = baseline_metrics.get("wape", float('inf'))
            new_wape = metrics.get("wape", float('inf'))
            
            if new_wape < baseline_wape:
                mlflow.set_model_version_stage(
                    name=model_name,
                    version=version,
                    stage=stage
                )
        
        return version
    
    def get_model_versions(
        self,
        model_name: str,
        stages: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Get model versions, optionally filtered by stage."""
        client = mlflow.MlflowClient()
        versions = client.get_latest_versions(
            model_name,
            stages=stages
        )
        
        return [
            {
                "version": v.version,
                "status": v.status,
                "current_stage": v.current_stage,
                "metrics": {k: v.metrics.get(k) for k in v.data if k in ["mae", "rmse", "mape", "wape"]},
                "tags": dict(v.tags) if v.tags else {},
            }
            for v in versions
        ]
    
    def transition_stage(
        self,
        model_name: str,
        version: int,
        target_stage: str,
    ) -> None:
        """Transition model to a different stage."""
        client = mlflow.MlflowClient()
        client.transition_model_version_stage(
            name=model_name,
            version=version,
            stage=target_stage
        )


class ExperimentLogger:
    """Logs experiment details during model training."""
    
    def __init__(self, tracker: MLflowTracker):
        self.tracker = tracker
    
    def log_training_run(
        self,
        run,
        model,
        train_metrics: Dict[str, float],
        val_metrics: Dict[str, float],
        params: Dict[str, Any],
        dataset_version: str,
        features_used: List[str],
    ) -> str:
        """Log a complete training run to MLflow."""
        # Log parameters
        self.tracker.log_params(params)
        
        # Log metrics
        self.tracker.log_metrics(train_metrics, step=1)
        self.tracker.log_metrics(val_metrics, step=1)
        
        # Log features as artifact
        features_df = pd.DataFrame({"feature": features_used})
        features_path = "/tmp/features.json"
        features_df.to_json(features_path, orient="records")
        self.tracker.log_artifact(features_path, "features")
        
        # Log dataset version
        self.tracker.log_artifact(
            f"/tmp/dataset_version_{dataset_version}.txt",
            "dataset_version"
        )
        
        # Model is logged separately
        
        return run.info.run_id


class ModelVersion:
    """Represents a model version with its metadata."""
    
    def __init__(
        self,
        version: str,
        model_name: str,
        metrics: Dict[str, float],
        stage: str,
        source_model_path: str,
        training_date: datetime,
        dataset_version: str,
        parameters: Dict[str, Any],
    ):
        self.version = version
        self.model_name = model_name
        self.metrics = metrics
        self.stage = stage
        self.source_model_path = source_model_path
        self.training_date = training_date
        self.dataset_version = dataset_version
        self.parameters = parameters
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "version": self.version,
            "model_name": self.model_name,
            "metrics": self.metrics,
            "stage": self.stage,
            "training_date": self.training_date.isoformat(),
            "dataset_version": self.dataset_version,
            "parameters": self.parameters,
        }


def compare_against_baseline(
    model_metrics: Dict[str, float],
    baseline_metrics: Dict[str, float],
    improvement_threshold: float = 0.01,
) -> bool:
    """Compare model metrics against baseline and determine if model is eligible for promotion."""
    if baseline_metrics is None:
        return True  # No baseline to compare against, eligible
    
    # Check if model is better than baseline in at least one key metric
    improvements = 0
    total_checks = 0
    
    for key in ["mae", "rmse", "wape"]:
        if key in baseline_metrics and key in model_metrics:
            total_checks += 1
            if model_metrics[key] < baseline_metrics[key] * (1 - improvement_threshold):
                improvements += 1
    
    # Model is eligible if it improves on at least one metric significantly
    return improvements > 0 or total_checks == 0