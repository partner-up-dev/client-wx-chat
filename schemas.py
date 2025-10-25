from pydantic import BaseModel, Field
from typing import List, Optional, Union

class DateTime(BaseModel):
    datetime: str = Field(..., description="The date and time in ISO 8601 format")
    put_off: Optional[int] = Field(None, description="The put off time in minutes")
    bring_ahead: Optional[int] = Field(None, description="The bring ahead time in minutes")

class Location(BaseModel):
    lng: float = Field(..., description="The longitude of the location")
    lat: float = Field(..., description="The latitude of the location")
    friendly_address: str = Field(..., description="A human-readable address")

class RouteItem(BaseModel):
    datetime: DateTime
    location: Location

class RideHailingRequest(BaseModel):
    title: str = Field(..., description="The title of the ride-hailing request")
    introduction: str = Field(..., description="A brief introduction for the ride-hailing request")
    route: List[RouteItem] = Field(..., description="A list of route items")

class CommuteRequest(BaseModel):
    title: str = Field(..., description="The title of the commute request")
    introduction: str = Field(..., description="A brief introduction for the commute request")
    route: List[RouteItem] = Field(..., description="A list of route items")
    on_at: str = Field(..., description="The time of day for commuting to the destination")
    off_at: str = Field(..., description="The time of day for commuting back from the destination")
    workdays: List[str] = Field(..., description="A list of workdays")
