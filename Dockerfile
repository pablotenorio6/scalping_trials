FROM python:3.10
WORKDIR C:\Users\pablo\Scalping_bot\binance_project
COPY . .
RUN pip3 install --upgrade pip
RUN pip3 install -r requirements.txt
CMD [ "python3", "main.py" ]