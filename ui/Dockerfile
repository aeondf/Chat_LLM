FROM python:3.12-slim
WORKDIR /ui
RUN pip install streamlit requests
COPY ui/streamlit_app.py .
CMD ["streamlit", "run", "streamlit_app.py", "--server.address", "0.0.0.0", "--server.port", "8501"]