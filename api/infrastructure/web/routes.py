from fastapi import APIRouter, Depends
from api.application.services.backtest_service import BacktestService
from api.application.repositories.abstract_repositories import IMarketDataRepository
from api.infrastructure.web.schemas import BacktestRequestSchema
from api.infrastructure.database.repositories.postgres_repository import get_repository
from .schemas import BacktestRequestSchema

router = APIRouter()

def get_backtest_service(
    repo: IMarketDataRepository = Depends(get_repository)
) -> BacktestService:
    return BacktestService(repository=repo)


@router.post("/v1/backtest", tags=["Backtest"]) 
# Opcional: response_model=BacktestResponseSchema
async def execute_backtest(
    request: BacktestRequestSchema,
    service: BacktestService = Depends(get_backtest_service)
):
    # MUDANÇA AQUI: de 'run_mvp' para 'run_backtest'
    results = await service.run_backtest(request)
    return results