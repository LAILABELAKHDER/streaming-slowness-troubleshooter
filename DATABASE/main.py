from fastapi import FastAPI, HTTPException, Body, status, APIRouter
from bson import ObjectId
from typing import List
from configuration import collection  # Connexion MongoDB asynchrone
from database.models import VideoQoEDocument, CaseRealtimeMetric, O46Metric
 # Ton modèle métier
from pydantic import BaseModel, Field
from fastapi.responses import Response
from bson import ObjectId  # nécessaire pour gérer les _id MongoDB
from pydantic_core.core_schema import ValidationInfo
from pydantic import GetJsonSchemaHandler
from typing import Any
from pydantic_core import core_schema
from pydantic import GetCoreSchemaHandler
from datetime import datetime, timedelta



app = FastAPI()
router = APIRouter()

class PyObjectId(ObjectId):
    @classmethod
    def __get_pydantic_core_schema__(cls, source_type, handler: GetCoreSchemaHandler):
        return core_schema.json_or_python_schema(
            python_schema=core_schema.is_instance_schema(ObjectId),
            json_schema=core_schema.str_schema()
        )

    @classmethod
    def __get_pydantic_validation_schema__(cls, _info: ValidationInfo):
        from pydantic import PlainValidator

        def validate(value: Any) -> ObjectId:
            if isinstance(value, ObjectId):
                return value
            if not ObjectId.is_valid(value):
                raise ValueError("Invalid ObjectId")
            return ObjectId(value)

        return PlainValidator(validate)


#MongoDB document output model
class VideoQoEMongoModel(VideoQoEDocument):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}

class VideoQoECollection(BaseModel):
    metrics: List[VideoQoEMongoModel]

# ------------------ ROUTES ------------------

@router.post(
    "/metrics/",
    response_description="Add new QoE metrics",
    response_model=VideoQoEMongoModel,
    status_code=status.HTTP_201_CREATED,
    response_model_by_alias=False
)
async def create_metrics(data: VideoQoEDocument = Body(...)):
    new_metrics = await collection.insert_one(data.model_dump(by_alias=True))
    created = await collection.find_one({"_id": new_metrics.inserted_id})
    return VideoQoEMongoModel(**created)


@router.get(
    "/metrics/",
    response_description="List all video metrics",
    response_model=VideoQoECollection,
    response_model_by_alias=False
)
async def list_all_metrics():
    docs = await collection.find().to_list(1000)
    return VideoQoECollection(metrics=docs)

@router.get(
    "/metrics/scenario/{scenario_id}",
    response_description="Get metrics by scenario ID",
    response_model=VideoQoECollection,
    response_model_by_alias=False
)
async def get_metrics_by_scenario(scenario_id: str):
    docs = await collection.find({"scenario_id": scenario_id}).to_list(1000)
    if not docs:
        raise HTTPException(status_code=404, detail=f"No metrics found for scenario_id={scenario_id}")
    return VideoQoECollection(metrics=docs)

@router.get(
    "/metrics/{id}",
    response_description="Get metrics by MongoDB _id",
    response_model=VideoQoEMongoModel,
    response_model_by_alias=False
)
async def get_metric_by_id(id: str):
    try:
        doc = await collection.find_one({"_id": ObjectId(id)})
        if doc:
            return doc
    except Exception:
        pass
    raise HTTPException(status_code=404, detail=f"Document with id={id} not found")

@router.delete(
    "/metrics/{id}",
    response_description="Delete a metric",
    status_code=status.HTTP_204_NO_CONTENT
)
async def delete_metric(id: str):
    result = await collection.delete_one({"_id": ObjectId(id)})
    if result.deleted_count == 1:
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    raise HTTPException(status_code=404, detail=f"Document with id={id} not found")

from datetime import datetime, timedelta

@router.get(
    "/metrics/scenario/{scenario_id}/video/{video_id}/realtime",
    response_description="Real-time QoE metrics flattened for Grafana Infinity",
    response_model=List[CaseRealtimeMetric],
    response_model_by_alias=False
)
async def get_realtime_metrics_for_grafana(
    scenario_id: str,
    video_id: str
):
    doc = await collection.find_one({
        "scenario_id": scenario_id,
        "video_id": video_id
    })
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No metrics for scenario_id={scenario_id}, video_id={video_id}"
        )

    rtm = doc["videoMetrics"]["reel_time_metrics"]
    buffers     = rtm["bufferLevel"]
    bitrates    = rtm["bitrate"]
    resolutions = rtm["resolution"]
    calc_brs    = rtm["calculatedBitrate"]

    start_time = datetime.utcnow()

    result: List[CaseRealtimeMetric] = []

    for idx, (buf, br, res, cbr) in enumerate(zip(buffers, bitrates, resolutions, calc_brs)):
        timestamp = (start_time + timedelta(seconds=idx)).isoformat() + "Z"

        # Calcul de calculatedBitrateNumeric
        try:
            calc_bitrate_numeric = int(cbr.split()[0]) if isinstance(cbr, str) and "Kbps" in cbr else 0
        except:
            calc_bitrate_numeric = 0

        # Extraire uniquement la hauteur
        try:
            _, height = map(int, res.lower().split("x"))
            resolution_height = height
        except:
            resolution_height = 0

        result.append(CaseRealtimeMetric(
            scenario_id=scenario_id,
            video_id=video_id,
            time_index=idx,
            timestamp=timestamp,
            bufferLevel=buf,
            bitrate=br,
            resolution_height=resolution_height,
            calculatedBitrate=cbr,
            calculatedBitrateNumeric=calc_bitrate_numeric
        ))

    return result

# Nouvelle route : renvoie tous les O46 (pour toutes les vidéos de tous les scénarios)
@router.get(
    "/metrics/o46/all",
    response_description="List of O46 scores by scenario and video",
    response_model=List[O46Metric],
    response_model_by_alias=False
)
async def get_all_o46_metrics():
    # On récupère tous les documents de la collection MongoDB
    docs = await collection.find().to_list(10000)

    result: List[O46Metric] = []

    for doc in docs:
        try:
            scenario_id_raw = doc.get("scenario_id")
            video_id_raw = doc.get("video_id")
            o46_raw = doc.get("videoMetrics_ITU", {}).get("O46")

            # Conversion explicite
            scenario_id = int(scenario_id_raw) if scenario_id_raw is not None else None
            video_id = int(video_id_raw) if video_id_raw is not None else None
            o46 = float(o46_raw) if o46_raw is not None else None

            if scenario_id is not None and video_id is not None and o46 is not None:
                result.append(O46Metric(
                    scenario_id=scenario_id,
                    video_id=video_id,
                    O46=o46
                ))
        except Exception:
            continue

    if not result:
        raise HTTPException(status_code=404, detail="No O46 metrics found.")

    return result

@router.get(
    "/metrics/scenario/{scenario_id}/videos/realtime",
    response_description="Real-time QoE metrics for all 3 videos of a scenario",
    response_model=List[CaseRealtimeMetric],
    response_model_by_alias=False
)
async def get_all_realtime_metrics_for_scenario(
    scenario_id: str
):
    docs = await collection.find({"scenario_id": scenario_id}).to_list(length=3)

    if not docs:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No metrics found for scenario_id={scenario_id}"
        )

    result: List[CaseRealtimeMetric] = []
    from datetime import datetime, timedelta
    start_time = datetime.utcnow()

    for doc in docs:
        rtm = doc.get("videoMetrics", {}).get("reel_time_metrics", {})
        buffers     = rtm.get("bufferLevel", [])
        bitrates    = rtm.get("bitrate", [])
        resolutions = rtm.get("resolution", [])
        calc_brs    = rtm.get("calculatedBitrate", [])

        video_id = doc.get("video_id")
        
        # Récupération de O46 depuis videoMetrics_ITU
        O46 = doc.get("videoMetrics_ITU", {}).get("O46", None)

        for idx, (buf, br, res, cbr) in enumerate(zip(buffers, bitrates, resolutions, calc_brs)):
            timestamp = (start_time + timedelta(seconds=idx)).isoformat() + "Z"

            try:
                calc_bitrate_numeric = int(cbr.split()[0]) if isinstance(cbr, str) and "Kbps" in cbr else 0
            except:
                calc_bitrate_numeric = 0

            try:
                _, height = map(int, res.lower().split("x"))
                resolution_height = height
            except:
                resolution_height = 0

            result.append(CaseRealtimeMetric(
                scenario_id=scenario_id,
                video_id=video_id,
                time_index=idx,
                timestamp=timestamp,
                bufferLevel=buf,
                bitrate=br,
                resolution_height=resolution_height,
                calculatedBitrate=cbr,
                calculatedBitrateNumeric=calc_bitrate_numeric,
                O46=O46  # <-- ajout ici
            ))

    result.sort(key=lambda x: x.resolution_height)

    return result


# Root test route
@router.get("/")
async def root():
    return {"message": "Welcome to the Video QoE API"}

# Register the router
app.include_router(router)
