from fastapi import APIRouter, Depends

from app.auth import verify_token
from app.models.ranking import RankingConfig, RankingConfigUpdate
from app.services import ranking_config_service

router = APIRouter(prefix="/api/v1/ranking", dependencies=[Depends(verify_token)])


@router.get("/config", response_model=RankingConfig)
async def get_ranking_config() -> RankingConfig:
    return await ranking_config_service.get_config()


@router.put("/config", response_model=RankingConfig)
async def update_ranking_config(update: RankingConfigUpdate) -> RankingConfig:
    return await ranking_config_service.update_config(update)
