from pydantic import BaseModel, RootModel, Field
from typing import List, Optional, Union

# ----------- Reel-Time Metrics -----------
class ReelTimeMetrics(BaseModel):
    bufferLevel: List[float]
    bitrate: List[int]
    resolution: List[str]
    calculatedBitrate: List[str]

class Stall(RootModel[List[float]]):
    pass

# Nouveau modèle Pydantic, prêt pour Grafana Infinity
class CaseRealtimeMetric(BaseModel):
    scenario_id: str
    video_id: str
    time_index: int
    timestamp: str 
    bufferLevel: float
    bitrate: int
    calculatedBitrate: str
    calculatedBitrateNumeric: int
    resolution_height: int
    O46 : float 

class O46Metric(BaseModel):
    scenario_id: int
    video_id: int
    O46: float
    
# ----------- Final Metrics -----------
class FinalMetrics(BaseModel):
    bufferLevel: str
    reportedBitrate: str
    resolution: str
    frameRate: str
    startupTime: str
    rebufferRatio: str
    videoStartFailure: str
    weightedAverageBitrate: str
    stallCount: str
    qualitySwitchCount: str
    calculatedBitrate: str
    stalls: List[Stall]

# ----------- Grouped Video Metrics -----------
class VideoMetrics(BaseModel):
    reel_time_metrics: ReelTimeMetrics
    final_metrics: FinalMetrics

# ----------- ITU Video Metrics -----------
class VideoMetricsITU(BaseModel):
    O23: float
    O34: List[float]
    O35: float
    O46: float

# ----------- Main Document -----------
class VideoQoEDocument(BaseModel):
    scenario_id: str
    video_id: str
    videoMetrics: VideoMetrics
    videoMetrics_ITU: VideoMetricsITU
