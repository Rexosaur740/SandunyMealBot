FROM python:3.12-slim

RUN apt-get update && apt-get upgrade -y && apt-get install --quiet --no-install-recommends --assume-yes netcat-traditional

WORKDIR /bot/

COPY /tg_bot/ .
COPY requirements.txt .

RUN python -m pip install --upgrade pip
RUN pip install -r requirements.txt --no-cache-dir

CMD [ "python", "main.py" ]