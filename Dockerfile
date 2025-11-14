FROM python:3.12-latest
LABEL authors="jjj"

ENTRYPOINT ["top", "-b"]
COPY requirements.txt .

RUN python -m pip install --upgrade pip setuptools wheel \
 && pip install --no-cache-dir -r requirements.txt \
 && pip install --no-cache-dir gunicorn

COPY . .
EXPOSE 80

CMD ["python", "app.py"]