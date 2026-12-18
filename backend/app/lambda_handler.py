"""Where Lambda starts. Mangum turns API Gateway requests into FastAPI ones."""

from mangum import Mangum

from .main import app

handler = Mangum(app, lifespan="off")
