FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir streamlit

COPY trabalho.py ./

EXPOSE 8501

CMD ["streamlit", "run", "trabalho.py", "--server.address=0.0.0.0", "--server.port=8501"]