from fastapi import APIRouter

from src.modules.pizzas_sizes.controllers.v1.pizza_size_controller import router as pizza_sizes_v1

router = APIRouter()
router.include_router(pizza_sizes_v1)

__all__ = ["router"]
