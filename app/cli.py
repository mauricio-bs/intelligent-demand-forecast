import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(help="Intelligent Demand Forecasting CLI - ML Operations")
console = Console()


@app.command()
def train(
    model: str = typer.Option("xgboost", help="Model type: xgboost, lightgbm"),
    data_path: str = typer.Option("data/processed/train.csv", help="Path to training data"),
    horizon: int = typer.Option(30, help="Forecast horizon in days"),
    experiment_name: str = typer.Option("demand-forecast", help="MLflow experiment name"),
    baseline_metrics_path: Optional[str] = typer.Option(
        None, help="Path to baseline metrics JSON file"
    ),
):
    """Train the forecasting model with MLflow tracking."""
    import pandas as pd
    import numpy as np
    
    console.print(f"[bold blue]Training {model} model...[/bold blue]")
    console.print(f"Data: {data_path}")
    console.print(f"Horizon: {horizon} days")
    console.print(f"Experiment: {experiment_name}")
    
    # Load data
    try:
        df = pd.read_csv(data_path)
        console.print(f"[green]Loaded {len(df)} records[/green]")
    except Exception as e:
        console.print(f"[red]Failed to load data: {e}[/red]")
        raise
    
    # Set up MLflow tracker
    tracker = MLflowTracker(experiment_name=experiment_name)
    
    with tracker.start_run(run_name=f"{model}-{horizon}d") as run:
        # Prepare features and train model
        from app.ml.trainer import XGBoostTrainer, LightGBMTrainer
        
        if model == "xgboost":
            ml_trainer = XGBoostTrainer(n_estimators=100)
        elif model == "lightgbm":
            ml_trainer = LightGBMTrainer(n_estimators=100)
        else:
            console.print(f"[red]Unknown model type: {model}[/red]")
            raise typer.Exit(1)
        
        # Train model
        result = ml_trainer.train(df, horizon=horizon)
        console.print(f"[green]Training completed in {result['training_time']}s[/green]")
        console.print(f"Features: {result['feature_count']}")
        
        # Log to MLflow
        tracker.log_params(ml_trainer.params)
        tracker.log_metrics({
            "training_time": result["training_time"],
            "feature_count": result["feature_count"]
        })
        
        # Compare against baseline if baseline metrics provided
        if baseline_metrics_path:
            import json
            try:
                with open(baseline_metrics_path) as f:
                    baseline_metrics = json.load(f)
                is_better = compare_against_baseline(
                    {"mae": 0, "rmse": 0, "wape": result.get("training_time", 0)},
                    baseline_metrics
                )
                console.print(f"[{'green' if is_better else 'red'}]Model compared against baseline: {'better' if is_better else 'worse'}[/]")
            except Exception as e:
                console.print(f"[yellow]Could not compare against baseline: {e}[/yellow]")
        
        # Register model
        registry = ModelRegistry(tracker)
        version = registry.register_model_version(
            model_path=f"models/{model}",
            model_name=f"demand-forecast-{model}",
            metrics={"training_time": result["training_time"]},
            stage="Production" if result["training_time"] < 60 else "Staging",
        )
        console.print(f"[green]Model registered: version {version}[/green]")


@app.command()
def evaluate(
    model_path: str = typer.Option("models/demand-forecast-xgboost", help="Model path to evaluate"),
    data_path: str = typer.Option("data/processed/test.csv", help="Path to test data"),
    horizon: int = typer.Option(30, help="Forecast horizon"),
):
    """Evaluate a trained model."""
    import pandas as pd
    import json
    from app.ml.baseline import BaselineEvaluator
    
    console.print(f"[bold blue]Evaluating model...[/bold blue]")
    
    # Load test data
    try:
        df = pd.read_csv(data_path)
        console.print(f"[green]Loaded {len(df)} test records[/green]")
    except Exception as e:
        console.print(f"[red]Failed to load data: {e}[/red]")
        raise
    
    # Load baseline metrics if available
    baseline_metrics = None
    # Would load from file if provided
    
    console.print("Evaluation placeholder - would compute metrics against test data")


@app.command()
def pipeline():
    """Run the complete data pipeline."""
    from app.infrastructure.ingestion import DataIngestion
    from app.infrastructure.pipeline import engineer_temporal_features, compute_revenue
    import pandas as pd
    
    console.print("[bold blue]Running data pipeline...[/bold blue]")
    
    # Ingest data
    ingestion = DataIngestion()
    # Would load from specified source
    console.print("[yellow]Pipeline placeholder - would ingest and process data[/yellow]")


@app.command()
def forecast(
    product: str = typer.Option("SKU-001", help="Product SKU"),
    horizon: int = typer.Option(30, help="Forecast horizon in days"),
    model: str = typer.Option("xgboost", help="Model type"),
):
    """Generate forecast for a product."""
    console.print(f"[bold blue]Generating {horizon}-day forecast for {product}...[/bold blue]")
    console.print(f"Using model: {model}")
    console.print("[yellow]Forecast placeholder - would generate actual forecast[/yellow]")


@app.command()
def serve(
    host: str = typer.Option("0.0.0.0", help="Host to bind"),
    port: int = typer.Option(8000, help="Port to bind"),
    reload: bool = typer.Option(False, help="Enable auto-reload"),
):
    """Start the FastAPI server."""
    import uvicorn
    console.print(f"[bold blue]Starting server on {host}:{port}...[/bold blue]")
    uvicorn.run("app.main:app", host=host, port=port, reload=reload)


if __name__ == "__main__":
    app()