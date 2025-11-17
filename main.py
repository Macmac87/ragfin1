"""
RAGFIN1 FastAPI Application
Main API server for remittance intelligence queries
"""

from fastapi import FastAPI, HTTPException, Header, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
import hashlib
import time

# Import core engine
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.rag_engine import RAGFin1Engine


# Pydantic models for API
class QueryRequest(BaseModel):
    """Request model for query endpoint"""
    question: str = Field(..., description="User's question about remittances")
    context: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Optional context (origin, destination, amount, etc)"
    )
    
    class Config:
        schema_extra = {
            "example": {
                "question": "What's the cheapest way to send $500 to Mexico?",
                "context": {
                    "origin": "USA",
                    "destination": "MEX",
                    "amount": 500
                }
            }
        }


class CompareRequest(BaseModel):
    """Request model for provider comparison"""
    amount: float = Field(..., gt=0, description="Amount to send")
    from_country: str = Field(..., min_length=2, max_length=3, description="Origin country code")
    to_country: str = Field(..., min_length=2, max_length=3, description="Destination country code")
    providers: Optional[List[str]] = Field(
        default=None,
        description="Optional list of specific providers to compare"
    )
    
    class Config:
        schema_extra = {
            "example": {
                "amount": 1000,
                "from_country": "USA",
                "to_country": "COL",
                "providers": ["wise", "western_union", "moneygram"]
            }
        }


class QueryResponse(BaseModel):
    """Response model for query endpoint"""
    answer: str
    intent: str
    sources: List[str]
    context_used: bool
    confidence: float
    timestamp: str


class ErrorResponse(BaseModel):
    """Error response model"""
    error: str
    detail: Optional[str] = None
    timestamp: str


# Initialize FastAPI app
app = FastAPI(
    title="RAGFIN1 API",
    description="Intelligent Remittance Information API powered by Claude AI",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize RAG engine (singleton)
rag_engine = None


@app.on_event("startup")
async def startup_event():
    """Initialize RAG engine on startup"""
    global rag_engine
    
    # Check if in test mode
    test_mode = os.getenv('TEST_MODE', 'false').lower() == 'true'
    
    api_key = os.getenv('ANTHROPIC_API_KEY')
    print(f"DEBUG main.py: API key from env: {api_key[:20] if api_key else 'NONE'}...")
    rag_engine = RAGFin1Engine(
        anthropic_api_key=os.getenv('ANTHROPIC_API_KEY'),
        pinecone_api_key=os.getenv('PINECONE_API_KEY'),
        database_url=os.getenv('DATABASE_URL'),
        redis_url=os.getenv('REDIS_URL'),
        test_mode=test_mode
    )
    
    print("✅ RAGFIN1 Engine initialized")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    global rag_engine
    if rag_engine:
        rag_engine.close()
    print("👋 RAGFIN1 Engine shutdown")


# Dependency for API key authentication
async def verify_api_key(x_api_key: Optional[str] = Header(None)) -> str:
    """
    Verify API key from header
    
    In production, this would:
    1. Hash the API key
    2. Look up in database
    3. Check rate limits
    4. Check subscription tier
    5. Log usage
    
    For now, we'll do basic validation
    """
    
    # Allow requests without API key in development
    if os.getenv('ENV', 'development') == 'development':
        return 'dev_user'
    
    if not x_api_key:
        raise HTTPException(
            status_code=401,
            detail="API key required. Include X-API-Key header."
        )
    
    # Hash the API key
    key_hash = hashlib.sha256(x_api_key.encode()).hexdigest()
    
    # TODO: Verify against database
    # For now, accept any non-empty key
    if len(x_api_key) < 20:
        raise HTTPException(
            status_code=401,
            detail="Invalid API key"
        )
    
    return key_hash


# Rate limiting middleware
@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    """
    Simple rate limiting middleware
    
    In production, use Redis for distributed rate limiting
    """
    
    # Skip rate limiting for health check
    if request.url.path == "/health":
        return await call_next(request)
    
    # Get API key from header
    api_key = request.headers.get('x-api-key', 'anonymous')
    
    # TODO: Implement proper rate limiting with Redis
    # For now, just pass through
    
    response = await call_next(request)
    return response


# Root endpoint
@app.get("/", tags=["General"])
async def root():
    """Root endpoint with API information"""
    return {
        "service": "RAGFIN1",
        "version": "1.0.0",
        "description": "Intelligent Remittance Information API",
        "docs": "/docs",
        "health": "/health"
    }


# Health check
@app.get("/health", tags=["General"])
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "engine": "ready" if rag_engine else "not_initialized"
    }


# Main query endpoint
@app.post(
    "/api/v1/query",
    response_model=QueryResponse,
    tags=["Queries"],
    summary="Ask a question about remittances"
)
async def query(
    request: QueryRequest,
    user_id: str = Depends(verify_api_key)
):
    """
    Process a natural language question about remittances
    
    Examples:
    - "What's the cheapest way to send $500 to Mexico?"
    - "How do I send money to Colombia?"
    - "Compare Western Union and Wise for Brazil transfers"
    - "What are the regulations for sending money to Argentina?"
    """
    
    if not rag_engine:
        raise HTTPException(
            status_code=503,
            detail="RAG engine not initialized"
        )
    
    try:
        start_time = time.time()
        
        result = rag_engine.process_query(
            query=request.question,
            context=request.context,
            user_id=user_id
        )
        
        # Add processing time
        result['processing_time_ms'] = int((time.time() - start_time) * 1000)
        
        return result
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing query: {str(e)}"
        )


# Provider comparison endpoint
@app.post(
    "/api/v1/compare",
    tags=["Comparisons"],
    summary="Compare remittance providers"
)
async def compare_providers(
    request: CompareRequest,
    user_id: str = Depends(verify_api_key)
):
    """
    Compare multiple remittance providers for a specific transfer
    
    Returns detailed comparison including:
    - Total costs and fees
    - Exchange rates
    - Delivery times
    - Provider ratings
    - Best options for different criteria
    """
    
    if not rag_engine:
        raise HTTPException(
            status_code=503,
            detail="RAG engine not initialized"
        )
    
    try:
        result = rag_engine.compare_providers(
            amount=request.amount,
            from_country=request.from_country.upper(),
            to_country=request.to_country.upper(),
            providers=request.providers
        )
        
        return result
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error comparing providers: {str(e)}"
        )


# Exchange rates endpoint
@app.get(
    "/api/v1/rates",
    tags=["Data"],
    summary="Get current exchange rates"
)
async def get_exchange_rates(
    from_currency: str,
    to_currency: str,
    user_id: str = Depends(verify_api_key)
):
    """
    Get current exchange rates between currencies
    
    Example: /api/v1/rates?from_currency=USD&to_currency=MXN
    """
    
    if not rag_engine:
        raise HTTPException(
            status_code=503,
            detail="RAG engine not initialized"
        )
    
    try:
        rate = rag_engine._get_exchange_rate(
            from_currency.upper(),
            to_currency.upper()
        )
        
        if rate is None:
            raise HTTPException(
                status_code=404,
                detail=f"Exchange rate not found for {from_currency} to {to_currency}"
            )
        
        return {
            "from": from_currency.upper(),
            "to": to_currency.upper(),
            "rate": rate,
            "timestamp": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching exchange rate: {str(e)}"
        )


# Providers list endpoint
@app.get(
    "/api/v1/providers",
    tags=["Data"],
    summary="List available providers"
)
async def list_providers(
    corridor: Optional[str] = None,
    user_id: str = Depends(verify_api_key)
):
    """
    List available remittance providers
    
    Optional filter by corridor (e.g., "USA-MEX")
    """
    
    if not rag_engine:
        raise HTTPException(
            status_code=503,
            detail="RAG engine not initialized"
        )
    
    try:
        if corridor:
            # Parse corridor
            parts = corridor.split('-')
            if len(parts) != 2:
                raise HTTPException(
                    status_code=400,
                    detail="Corridor format should be 'ORIGIN-DESTINATION' (e.g., 'USA-MEX')"
                )
            
            providers = rag_engine._get_providers_for_corridor(
                parts[0].upper(),
                parts[1].upper()
            )
        else:
            # Return all providers (would need new method)
            providers = []
        
        return {
            "providers": providers,
            "count": len(providers),
            "corridor": corridor
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching providers: {str(e)}"
        )


# Regulations endpoint
@app.get(
    "/api/v1/regulations/{country_code}",
    tags=["Data"],
    summary="Get regulatory information for a country"
)
async def get_regulations(
    country_code: str,
    user_id: str = Depends(verify_api_key)
):
    """
    Get regulatory and compliance information for a specific country
    
    Returns information about:
    - Regulatory bodies
    - Key regulations
    - Compliance requirements
    - Transaction limits
    """
    
    if not rag_engine:
        raise HTTPException(
            status_code=503,
            detail="RAG engine not initialized"
        )
    
    try:
        # This would query the regulations table
        # For now, return placeholder
        return {
            "country": country_code.upper(),
            "regulatory_body": "Information not yet available",
            "key_regulations": [],
            "compliance_requirements": {},
            "note": "Regulatory data coming soon"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching regulations: {str(e)}"
        )


# Corridor statistics endpoint
@app.get(
    "/api/v1/corridors/{origin}/{destination}/stats",
    tags=["Data"],
    summary="Get statistics for a remittance corridor"
)
async def get_corridor_stats(
    origin: str,
    destination: str,
    user_id: str = Depends(verify_api_key)
):
    """
    Get statistical data for a specific remittance corridor
    
    Returns:
    - Annual remittance volume
    - Average transaction size
    - Average costs
    - Popular providers
    - Trends
    """
    
    if not rag_engine:
        raise HTTPException(
            status_code=503,
            detail="RAG engine not initialized"
        )
    
    try:
        stats = rag_engine._get_corridor_stats(
            origin.upper(),
            destination.upper()
        )
        
        if not stats:
            raise HTTPException(
                status_code=404,
                detail=f"No data found for corridor {origin}-{destination}"
            )
        
        return {
            "corridor": f"{origin.upper()} → {destination.upper()}",
            "stats": stats,
            "timestamp": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching corridor stats: {str(e)}"
        )


# Error handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler"""
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc) if os.getenv('ENV') == 'development' else "An error occurred",
            "timestamp": datetime.now().isoformat()
        }
    )

@app.post("/api/v1/direct")
async def direct_query(
    origin: str,
    destination: str,
    amount: float = 500.0
):
    """
    Direct database query without LLM processing
    Returns raw corridor data
    """
    try:
        import sys
        sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from ragfin1_db import RAGFIN1Database
        
        db = RAGFIN1Database()
        latest = db.get_latest_corridor("Western Union", origin, destination)
        db.close()
        
        if not latest:
            return {
                "success": False,
                "error": f"No data found for {origin} → {destination}",
                "available_corridors": [
                    "US → MX",
                    "US → VE", 
                    "US → CO",
                    "US → PE",
                    "US → BR"
                ]
            }
        
        return {
            "success": True,
            "provider": latest["provider"],
            "corridor": f"{origin} → {destination}",
            "send_amount": latest["send_amount"],
            "fee": latest["fee"],
            "exchange_rate": latest["exchange_rate"],
            "total_cost": latest["total_cost"],
            "recipient_receives": latest["recipient_receives"],
            "estimated_delivery": latest["estimated_delivery"],
            "timestamp": latest["timestamp"],
            "note": "Real data from RAGFIN1 database - Direct query (no LLM)"
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


if __name__ == "__main__":
    import uvicorn
    
    port = int(os.getenv('PORT', 8000))
    
    print(f"""
    ╔═══════════════════════════════════════╗
    ║         RAGFIN1 API Server            ║
    ║                                       ║
    ║  Starting on http://0.0.0.0:{port}     ║
    ║  Docs: http://localhost:{port}/docs    ║
    ╚═══════════════════════════════════════╝
    """)
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port,
        reload=os.getenv('ENV') == 'development'
    )


