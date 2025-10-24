ARG AIRFLOW_VERSION=2.9.2
ARG AIRFLOW_HOME=/opt/airflow
ARG PYTHON_BASE=3.10

FROM apache/airflow:${AIRFLOW_VERSION}-python${PYTHON_BASE}

ENV AIRFLOW_HOME=${AIRFLOW_HOME}

# Copy requirements file first to leverage Docker cache
COPY requirements.txt ${AIRFLOW_HOME}/requirements.txt

RUN pip install --no-cache-dir "apache-airflow==${AIRFLOW_VERSION}" -r ${AIRFLOW_HOME}/requirements.txt