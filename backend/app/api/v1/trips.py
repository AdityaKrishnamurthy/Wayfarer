import uuid
from datetime import date
from typing import List
from fastapi import APIRouter, HTTPException, Depends, status
from ...schemas import (
    TripBriefCreate,
    TripBriefUpdate,
    TripBrief,
    TripPlan,
    TripListItem,
    TripSelectionUpdate,
    ParsedPreferenceResult,
    ParsePreferenceRequest,
    ErrorCode,
)
from ...db import TripRepository, get_trip_repository
from ...services.rate_limit import limit_preference_parsing, limit_research
from ...services.preference_parser import PreferenceParserService, get_preference_parser_service

router = APIRouter(prefix="/trips", tags=["trips"])


def _reject_past_start(start_date):
    # Stored trips may already be in the past; only new or edited dates are checked
    if start_date is not None and start_date < date.today():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": ErrorCode.VALIDATION_ERROR.value, "message": "start_date cannot be in the past"}
        )


@router.post(
    "/parse-preference",
    dependencies=[Depends(limit_preference_parsing)],
    response_model=ParsedPreferenceResult,
    summary="Parse natural-language trip prompt into structured brief"
)
async def parse_preference(
    payload: ParsePreferenceRequest,
    parser: PreferenceParserService = Depends(get_preference_parser_service)
):
    return await parser.parse(payload.prompt)


@router.post(
    "",
    response_model=TripPlan,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new trip brief"
)
async def create_trip(
    payload: TripBriefCreate,
    repo: TripRepository = Depends(get_trip_repository)
):
    _reject_past_start(payload.start_date)
    trip_id = f"trip_{uuid.uuid4().hex[:12]}"
    brief = TripBrief(
        id=trip_id,
        **payload.model_dump(),
        confirmed_by_user=False
    )
    plan = TripPlan(
        trip_id=trip_id,
        brief=brief,
    )
    return repo.save_trip(plan)


@router.get(
    "",
    response_model=List[TripListItem],
    summary="List all trips"
)
async def list_trips(
    repo: TripRepository = Depends(get_trip_repository)
):
    return repo.list_trips()


@router.get(
    "/{trip_id}",
    response_model=TripPlan,
    summary="Get trip plan by ID"
)
async def get_trip(
    trip_id: str,
    repo: TripRepository = Depends(get_trip_repository)
):
    trip = repo.get_trip(trip_id)
    if not trip:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": ErrorCode.NOT_FOUND.value, "message": f"Trip {trip_id} not found"}
        )
    return trip


@router.put(
    "/{trip_id}",
    response_model=TripPlan,
    summary="Update trip brief"
)
async def update_trip(
    trip_id: str,
    payload: TripBriefUpdate,
    repo: TripRepository = Depends(get_trip_repository)
):
    trip = repo.get_trip(trip_id)
    if not trip:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": ErrorCode.NOT_FOUND.value, "message": f"Trip {trip_id} not found"}
        )

    update_data = payload.model_dump(exclude_unset=True)
    _reject_past_start(update_data.get("start_date"))
    current_brief_data = trip.brief.model_dump()
    changed = any(current_brief_data.get(key) != value for key, value in update_data.items())
    current_brief_data.update(update_data)

    # Revalidate full brief
    updated_brief = TripBrief.model_validate(current_brief_data)
    if changed:
        # Results researched for the old brief no longer apply; require re-confirmation
        updated_brief.confirmed_by_user = False
        trip.clear_research()
    trip.brief = updated_brief
    return repo.save_trip(trip)


@router.put(
    "/{trip_id}/selection",
    response_model=TripPlan,
    summary="Choose a flight and/or hotel from the researched options and recompute the plan"
)
async def update_selection(trip_id: str, payload: TripSelectionUpdate):
    from ...orchestration import get_orchestrator
    if payload.flight_id is None and payload.hotel_id is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": ErrorCode.VALIDATION_ERROR.value, "message": "Provide flight_id and/or hotel_id"}
        )
    try:
        return await get_orchestrator().reselect(trip_id, payload.flight_id, payload.hotel_id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": ErrorCode.NOT_FOUND.value, "message": str(e)}
        )
    except LookupError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": ErrorCode.VALIDATION_ERROR.value, "message": str(e)}
        )


@router.post(
    "/{trip_id}/confirm",
    response_model=TripPlan,
    summary="Confirm trip brief before starting agent research"
)
async def confirm_trip_brief(
    trip_id: str,
    repo: TripRepository = Depends(get_trip_repository)
):
    trip = repo.get_trip(trip_id)
    if not trip:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": ErrorCode.NOT_FOUND.value, "message": f"Trip {trip_id} not found"}
        )
    trip.brief.confirmed_by_user = True
    return repo.save_trip(trip)


@router.post(
    "/{trip_id}/run",
    dependencies=[Depends(limit_research)],
    response_model=TripPlan,
    summary="Trigger multi-agent research and planning orchestration"
)
async def run_trip_orchestration(trip_id: str, force_refresh: bool = False):
    from ...orchestration import get_orchestrator
    orchestrator = get_orchestrator()
    try:
        return await orchestrator.run(trip_id, force_refresh=force_refresh)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": ErrorCode.NOT_FOUND.value, "message": str(e)}
        )



@router.delete(
    "/{trip_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a trip"
)
async def delete_trip(
    trip_id: str,
    repo: TripRepository = Depends(get_trip_repository)
):
    deleted = repo.delete_trip(trip_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": ErrorCode.NOT_FOUND.value, "message": f"Trip {trip_id} not found"}
        )
