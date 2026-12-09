import pyodbc
from datetime import datetime
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from database import get_db, init_db

app = FastAPI(title="Polaris Event Registration API")

init_db()


#Məlumat Şablonları
class EventCreate(BaseModel):
    name: str = Field(..., min_length=1, examples=["Python Meetup"])
    date: datetime = Field(..., examples=["2026-12-20T18:00:00"])
    capacity: int = Field(..., gt=0, examples=[50])


class RegistrationCreate(BaseModel):
    name: str = Field(..., min_length=1, examples=["İlahə Zeynalova"])
    email: EmailStr = Field(..., examples=["ilahe@example.com"])


#1. Yeni tədbir yaratmaq
@app.post("/events", status_code=status.HTTP_201_CREATED)
def create_event(event: EventCreate):
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO events (name, event_date, capacity)
            OUTPUT INSERTED.id
            VALUES (?, ?, ?)
            """,
            (event.name, event.date, event.capacity),
        )
        new_id = cursor.fetchone()[0]
        conn.commit()

        return {
            "id": new_id,
            "name": event.name,
            "date": event.date.isoformat(),
            "capacity": event.capacity,
        }
    except Exception as e:
        conn.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Tədbir yaradılarkən xəta baş verdi: {str(e)}",
        )
    finally:
        cursor.close()
        conn.close()


#2. Tədbirə qeydiyyat
@app.post("/events/{event_id}/registrations", status_code=status.HTTP_201_CREATED)
def register_for_event(event_id: int, registration: RegistrationCreate):
    conn = get_db()
    cursor = conn.cursor()
    try:
        # 1. Tədbirin mövcudluğunu yoxlayırıq və sətiri kilidləyirik
        cursor.execute(
            "SELECT capacity FROM events WITH (UPDLOCK, HOLDLOCK) WHERE id = ?",
            (event_id,),
        )
        event = cursor.fetchone()

        if not event:
            conn.rollback()
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Göstərilən ID-yə uyğun tədbir tapılmadı.",
            )

        capacity = event[0]

        # 2. Mövcud qeydiyyatların sayını yoxlayırıq
        cursor.execute(
            "SELECT COUNT(*) FROM registrations WHERE event_id = ?",
            (event_id,),
        )
        registered_count = cursor.fetchone()[0]

        if registered_count >= capacity:
            conn.rollback()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Tədbirdə boş yer qalmayıb.",
            )

        # 3. Qeydiyyatı əlavə edirik
        clean_email = registration.email.lower()
        cursor.execute(
            """
            INSERT INTO registrations (event_id, name, email)
            OUTPUT INSERTED.id
            VALUES (?, ?, ?)
            """,
            (event_id, registration.name, clean_email),
        )
        reg_id = cursor.fetchone()[0]
        conn.commit()

        return {
            "id": reg_id,
            "event_id": event_id,
            "name": registration.name,
            "email": clean_email,
            "message": "Qeydiyyat uğurla tamamlandı.",
        }

    except pyodbc.IntegrityError:
        conn.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu e-poçt ünvanı ilə artıq bu tədbirə qeydiyyatdan keçilib.",
        )
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Daxili server xətası: {str(e)}",
        )
    finally:
        cursor.close()
        conn.close()


#3. Tədbir haqqında məlumat almaq
@app.get("/events/{event_id}")
def get_event_details(event_id: int):
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT id, name, event_date, capacity FROM events WHERE id = ?",
            (event_id,),
        )
        event = cursor.fetchone()

        if not event:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Göstərilən ID-yə uyğun tədbir tapılmadı.",
            )

        cursor.execute(
            "SELECT COUNT(*) FROM registrations WHERE event_id = ?",
            (event_id,),
        )
        registered_count = cursor.fetchone()[0]
        remaining_spots = event[3] - registered_count

        return {
            "id": event[0],
            "name": event[1],
            "date": event[2].isoformat(),
            "capacity": event[3],
            "registered_count": registered_count,
            "remaining_spots": remaining_spots,
        }
    finally:
        cursor.close()
        conn.close()