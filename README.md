# Polaris Academy — Tədbir Qeydiyyat API-si

Bu layihə tədbirlərin yaradılması, iştirakçıların qeydiyyata alınması və tədbirdəki boş yerlərin izlənilməsi üçün hazırlanmış REST API-dir.

**Texnologiyalar:** Python 3, FastAPI, Pydantic, Microsoft SQL Server (`pyodbc`)

---

## Layihənin İşə Salınması

1. SQL Server Management Studio-da (SSMS) `PolarisEventsDB` adlı verilənlər bazası yaradın:
   ```sql
   CREATE DATABASE PolarisEventsDB;
   ```

2. Repozitoriyanı klonlayın və layihə qovluğuna daxil olun:
   ```bash
   git clone https://github.com/zilaha06/polaris-event-api.git
   cd polaris-event-api
   ```

3. Virtual mühit (`venv`) yaradın və aktivləşdirin:
   ```bash
   python -m venv venv
   # Windows (CMD/PowerShell):
   venv\Scripts\activate
   # Windows (Git Bash):
   source venv/Scripts/activate
   ```

4. Lazımi kitabxanaları quraşdırın:
   ```bash
   pip install -r requirements.txt
   ```

5. `database.py` faylında `SERVER` dəyişənini öz SQL Server adınıza uyğunlaşdırın və serveri işə salın:
   ```bash
   uvicorn main:app --reload
   ```
   API `http://127.0.0.1:8000` ünvanında işə düşəcək. İnteraktiv test üçün brauzerdə `http://127.0.0.1:8000/docs` səhifəsini aça bilərsiniz.

---

## Endpointlər və Nümunə Sorğular

### 1. Yeni tədbir yaratmaq (`POST /events`)
**Sorğu:**
```bash
curl -X POST "http://127.0.0.1:8000/events" \
     -H "Content-Type: application/json" \
     -d '{
           "name": "Python Meetup",
           "date": "2026-12-20T18:00:00",
           "capacity": 50
         }'
```
**Cavab (`201 Created`):**
```json
{
  "id": 1,
  "name": "Python Meetup",
  "date": "2026-12-20T18:00:00",
  "capacity": 50
}
```

### 2. Tədbirə qeydiyyat (`POST /events/{id}/registrations`)
**Sorğu:**
```bash
curl -X POST "http://127.0.0.1:8000/events/1/registrations" \
     -H "Content-Type: application/json" \
     -d '{
           "name": "İlahə Zeynalova",
           "email": "ilahe@example.com"
         }'
```
**Cavab (`201 Created`):**
```json
{
  "id": 1,
  "event_id": 1,
  "name": "İlahə Zeynalova",
  "email": "ilahe@example.com",
  "message": "Qeydiyyat uğurla tamamlandı."
}
```

### 3. Tədbir haqqında məlumat (`GET /events/{id}`)
**Sorğu:**
```bash
curl -X GET "http://127.0.0.1:8000/events/1"
```
**Cavab (`200 OK`):**
```json
{
  "id": 1,
  "name": "Python Meetup",
  "date": "2026-12-20T18:00:00",
  "capacity": 50,
  "registered_count": 1,
  "remaining_spots": 49
}
```

---

## Texniki Suallara Cavablar

### 1. İki nəfər tədbirin son boş yerinə eyni anda qeydiyyatdan keçməyə çalışarsa, nə baş verər? Yazdığınız kod bu vəziyyətdə necə işləyir?
Əgər sistemdə heç bir qoruma olmasaydı, eyni anda sorğu göndərən iki nəfər son boş yeri eyni vaxtda görər və sistem tutumdan artıq adamı qeydiyyata alardı. Mənim yazdığım kodda isə verilənlər bazası səviyyəsində sətir kilidləməsindən (`WITH (UPDLOCK, HOLDLOCK)`) və tranzaksiyalardan istifadə olunub. Sorğulardan biri həmin tədbir sətrini oxuduqda üzərinə kilid qoyur və ikinci sorğu birinci istifadəçinin qeydiyyatı tamamlanana (`commit`) qədər növbədə gözləyir. Birinci şəxs son yeri tutduqdan sonra ikinci sorğu artıq yer qalmadığını görür və ona `400 Bad Request` xətası qaytarılır.

### 2. Tutaq ki, tədbir 100 000 nəfərlikdir və qeydiyyat açılan kimi bütün iştirakçılar bir dəqiqə ərzində qeydiyyatdan keçməyə çalışırlar. Sisteminizdə ilk olaraq hansı problem yarana bilər və bu problemi necə həll edərdiniz?
Bir dəqiqədə 100 000 sorğu gəldikdə, kodumuzdakı kilidləmə mexanizminə görə bütün istifadəçilər bazada tək bir növbəyə düşəcək və bu da ciddi gecikmələrə (timeout xətalarına) və verilənlər bazası bağlantılarının tükənməsinə səbəb olacaq. Bu problemi həll etmək üçün boş yer sayğacını ağır SQL bazası əvəzinə yaddaşdaxili (RAM) sistemdə — məsələn, **Redis**-də atomik əməliyyatlarla (`DECR`) idarə edərdim ki, yer yoxlaması millisaniyələr içində tamamlansın. Yeri təsdiqlənən qeydiyyatları isə birbaşa SQL Server-ə yazmaq yerinə növbə sisteminə (**RabbitMQ** və ya **Kafka**) ötürər və arxa fonda işləyən worker-lər vasitəsilə mərhələli şəkildə bazaya yazardım.