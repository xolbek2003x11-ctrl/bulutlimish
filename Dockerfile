# Rasmiy yengil vaznli Python bazaviy obrazi
FROM python:3.11-slim

# Konteyner ichidagi ishchi katalog
WORKDIR /app

# Bog'liqliklar ro'yxatini nusxalash va o'rnatish (keshlashdan unumli foydalanish)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Loyihaning qolgan kod fayllarini ko'chirish
COPY . .

# Xavfsizlik uchun root bo'lmagan foydalanuvchi yaratish
RUN useradd -m appuser && chown -R appuser:appuser /app
USER appuser

# Ilova ishlaydigan tarmoq portini ochish
EXPOSE 5000

# Ishlab chiqarish serveri orqali ilovani ishga tushirish
CMD ["sh", "-c", "gunicorn --bind 0.0.0.0:${PORT:-5000} app:app"]
