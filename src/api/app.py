import os
import numpy as np
from typing import List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

from ..recommender import (
    HybridRecommender,
    S3ModelStorage,
    FeedbackInteraction,
    Template
)
from .schemas import (
    TemplateSchema,
    FeedbackInteractionSchema,
    RecommendationsRequest,
    RecommendationResponse,
    AddInteractionsRequest,
    ModelVersionInfo,
    RecommendationExplanation
)

app = FastAPI(
    title="Hybrid Recommender API",
    description="API for hybrid recommender system combining embeddings and matrix factorization",
    version="1.0.0"
)

storage = None
recommender: Optional[HybridRecommender] = None


def get_storage():
    global storage
    if storage is None:
        bucket_name = os.getenv('S3_BUCKET_NAME', 'recommender-models')
        endpoint_url = os.getenv('S3_ENDPOINT_URL')
        aws_access_key_id = os.getenv('AWS_ACCESS_KEY_ID')
        aws_secret_access_key = os.getenv('AWS_SECRET_ACCESS_KEY')
        
        storage = S3ModelStorage(
            bucket_name=bucket_name,
            endpoint_url=endpoint_url,
            aws_access_key_id=aws_access_key_id,
            aws_secret_access_key=aws_secret_access_key
        )
    return storage


def get_recommender():
    global recommender
    if recommender is None:
        storage = get_storage()
        recommender = HybridRecommender(
            embedding_weight=float(os.getenv('EMBEDDING_WEIGHT', '0.5')),
            mf_weight=float(os.getenv('MF_WEIGHT', '0.5')),
            storage=storage
        )
        
        try:
            recommender.load_model()
        except (ValueError, Exception) as e:
            print(f"No existing model found or failed to load: {e}")
    
    return recommender


@app.get("/")
async def root():
    return {
        "name": "Hybrid Recommender API",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.post("/templates", status_code=201)
async def add_templates(templates: List[TemplateSchema]):
    rec = get_recommender()
    
    template_objects = [
        Template(
            template_id=t.template_id,
            embedding=np.array(t.embedding, dtype=np.float32),
            metadata=t.metadata
        )
        for t in templates
    ]
    
    rec.add_templates(template_objects)
    
    return {"message": f"Added {len(templates)} templates", "count": len(templates)}


@app.post("/interactions")
async def add_interactions(request: AddInteractionsRequest):
    rec = get_recommender()
    
    interactions = [
        FeedbackInteraction(
            user_id=i.user_id,
            template_id=i.template_id,
            score=i.score,
            timestamp=i.timestamp
        )
        for i in request.interactions
    ]
    
    if request.incremental and rec.mf_recommender.is_trained:
        rec.incremental_update(interactions, partial_iterations=3)
        message = f"Incrementally updated with {len(interactions)} interactions"
    else:
        rec.add_interactions(interactions, train=True)
        message = f"Added and trained with {len(interactions)} interactions"
    
    return {
        "message": message,
        "count": len(interactions),
        "total_interactions": rec.interaction_count
    }


@app.post("/recommendations", response_model=List[RecommendationResponse])
async def get_recommendations(request: RecommendationsRequest):
    rec = get_recommender()
    
    if not rec.mf_recommender.is_trained:
        raise HTTPException(
            status_code=400,
            detail="Model not trained yet. Please add interactions first."
        )
    
    if request.user_id not in rec.mf_recommender.user_id_map:
        raise HTTPException(
            status_code=404,
            detail=f"User {request.user_id} not found"
        )
    
    results = rec.get_recommendations(
        user_id=request.user_id,
        top_k=request.top_k,
        exclude_ids=request.exclude_ids
    )
    
    response = [
        RecommendationResponse(
            template_id=r.template_id,
            score=r.score,
            explanation=RecommendationExplanation(**r.explanation),
            metadata=r.metadata
        )
        for r in results
    ]
    
    return response


@app.post("/model/save")
async def save_model():
    rec = get_recommender()
    
    try:
        version = rec.save_model()
        return {
            "message": "Model saved successfully",
            "version": version
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/model/load")
async def load_model(version: Optional[str] = None):
    rec = get_recommender()
    
    try:
        rec.load_model(version)
        return {
            "message": "Model loaded successfully",
            "version": rec.version,
            "interaction_count": rec.interaction_count
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.get("/model/versions", response_model=List[ModelVersionInfo])
async def list_versions():
    rec = get_recommender()
    
    try:
        versions = rec.list_model_versions()
        return [ModelVersionInfo(**v) for v in versions]
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/model/info")
async def get_model_info():
    rec = get_recommender()
    
    return {
        "version": rec.version,
        "interaction_count": rec.interaction_count,
        "is_trained": rec.mf_recommender.is_trained,
        "num_users": len(rec.mf_recommender.user_id_map),
        "num_items": len(rec.mf_recommender.item_id_map),
        "num_templates": len(rec.embedding_recommender.templates),
        "embedding_weight": rec.embedding_weight,
        "mf_weight": rec.mf_weight
    }
