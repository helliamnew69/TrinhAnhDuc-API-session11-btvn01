from datetime import datetime, timezone

from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    Request,
    status
)

from pydantic import (
    BaseModel,
    Field,
    field_validator
)

from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Boolean
)

from sqlalchemy.exc import SQLAlchemyError

from sqlalchemy.orm import (
    declarative_base,
    sessionmaker,
    Session
)

DATABASE_URL = "mysql+pymysql://root:password@localhost:3306/ecommerce_db"

engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


class ParkingSlotModel(Base):
    __tablename__ = "parking_slots"

    id = Column(Integer, primary_key=True, index=True)

    slot_code = Column(
        String(50),
        unique=True,
        nullable=False
    )

    zone_name = Column(
        String(255),
        nullable=False
    )

    max_weight = Column(
        Integer,
        nullable=False
    )

    is_available = Column(
        Boolean,
        default=True,
        nullable=False
    )


Base.metadata.create_all(bind=engine)


class ParkingSlotCreate(BaseModel):
    slot_code: str

    zone_name: str = Field(
        min_length=3
    )

    max_weight: int

    @field_validator("zone_name")
    @classmethod
    def validate_zone_name(cls, value):
        if not value.strip():
            raise ValueError("zone_name cannot be empty")
        return value

    @field_validator("max_weight")
    @classmethod
    def validate_max_weight(cls, value):
        if value <= 0:
            raise ValueError("max_weight must be greater than 0")
        return value


app = FastAPI()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def response_wrapper(
    status_code,
    message,
    error,
    data,
    path
):
    return {
        "statusCode": status_code,
        "message": message,
        "error": error,
        "data": data,
        "path": path,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat()
    }


@app.post(
    "/parking-slots",
    status_code=status.HTTP_201_CREATED
)
def create_parking_slot(
    parking_slot: ParkingSlotCreate,
    request: Request,
    db: Session = Depends(get_db)
):

    new_slot = ParkingSlotModel(
        slot_code=parking_slot.slot_code,
        zone_name=parking_slot.zone_name,
        max_weight=parking_slot.max_weight
    )

    try:

        db.add(new_slot)

        db.commit()

        db.refresh(new_slot)

        return response_wrapper(
            status.HTTP_201_CREATED,
            "Parking slot created successfully",
            None,
            {
                "id": new_slot.id,
                "slot_code": new_slot.slot_code,
                "zone_name": new_slot.zone_name,
                "max_weight": new_slot.max_weight,
                "is_available": new_slot.is_available
            },
            str(request.url.path)
        )

    except SQLAlchemyError:

        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Parking slot already exists"
        )


@app.get("/parking-slots")
def get_parking_slots(
    request: Request,
    db: Session = Depends(get_db)
):

    slots = db.query(
        ParkingSlotModel
    ).all()

    data = []

    for slot in slots:
        data.append(
            {
                "id": slot.id,
                "slot_code": slot.slot_code,
                "zone_name": slot.zone_name,
                "max_weight": slot.max_weight,
                "is_available": slot.is_available
            }
        )

    return response_wrapper(
        status.HTTP_200_OK,
        "Get parking slots successfully",
        None,
        data,
        str(request.url.path)
    )


@app.get("/parking-slots/{slot_id}")
def get_parking_slot(
    slot_id: int,
    request: Request,
    db: Session = Depends(get_db)
):

    slot = (
        db.query(ParkingSlotModel)
        .filter(
            ParkingSlotModel.id == slot_id
        )
        .first()
    )

    if slot is None:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Parking slot not found"
        )

    return response_wrapper(
        status.HTTP_200_OK,
        "Get parking slot successfully",
        None,
        {
            "id": slot.id,
            "slot_code": slot.slot_code,
            "zone_name": slot.zone_name,
            "max_weight": slot.max_weight,
            "is_available": slot.is_available
        },
        str(request.url.path)
    )