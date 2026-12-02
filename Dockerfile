FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1
WORKDIR /srv
COPY --chmod=644 app.py .
RUN useradd --system --no-create-home runit
USER runit
EXPOSE 8080
CMD ["python", "app.py"]
