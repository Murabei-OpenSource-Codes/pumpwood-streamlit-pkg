"""Register Dashboard on Auth App."""
import os
from loguru import logger
from pumpwood_communication.microservices import PumpWoodMicroService


class PumpwoodStreamlitRegister:
    """Class to help register dashboard on pumpwood routes."""

    TEMPLATE_ROUTE_URL = "/streamlit/{dashboard_name}"
    """Template route URL."""

    TEMPLATE_SERVICE_NAME = "streamlit-{dashboard_name}"
    """Template service URL."""

    TEMPLATE_SERVICE_DESCRIPTION = "Streamlit Dashboard | {dashboard_name}"
    """Template service URL."""

    TEMPLATE_SERVICE_NOTES = "Streamlit Dashboard | {dashboard_name}"
    """Template service URL."""

    TEMPLATE_ROUTE_NAME = "streamlit-{dashboard_name}"
    """Template service URL."""

    TEMPLATE_ROUTE_DESCRIPTION = "Streamlit Dashboard | {dashboard_name}"
    """Template service URL."""

    TEMPLATE_ROUTE_NOTES = "Streamlit Dashboard | {dashboard_name}"
    """Template service URL."""

    @classmethod
    def run(cls):
        """Run Dashboard registering on Pumpwood routes."""
        # Microservice
        MICROSERVICE_NAME = os.getenv("MICROSERVICE_NAME")
        MICROSERVICE_URL = os.getenv("MICROSERVICE_URL")
        MICROSERVICE_USERNAME = os.getenv("MICROSERVICE_USERNAME")
        MICROSERVICE_PASSWORD = os.getenv("MICROSERVICE_PASSWORD")

        # Kong and Streamlit configs
        DASHBOARD_NAME = os.getenv("DASHBOARD_NAME")
        SERVICE_URL = os.getenv("SERVICE_URL")
        ROUTE_URL = "/streamlit/" + DASHBOARD_NAME

        # Register Service
        logger.info("## Registering streamlit dashboard: [{}]", DASHBOARD_NAME)
        logger.info("## Service URL: [{}]", SERVICE_URL)
        logger.info("## Route URL: [{}]", ROUTE_URL)
        logger.info("## Microservice Username: [{}]", MICROSERVICE_USERNAME)

        # Creating Microservice
        logger.info("## Log in PumpWoodMicroService")
        try:
            microservice = PumpWoodMicroService(
                name=MICROSERVICE_NAME, server_url=MICROSERVICE_URL,
                username=MICROSERVICE_USERNAME, password=MICROSERVICE_PASSWORD)
            microservice.login()
        except Exception as e:
            msg = (
                "I was not possible to login at auth using "
                "'{microservice_username}' service user")\
                .format(microservice_username=MICROSERVICE_USERNAME)
            logger.error(msg)
            raise e
        try:
            service_object = microservice.save({
                "model_class": "KongService",
                'service_url': SERVICE_URL,
                'service_name': cls.TEMPLATE_SERVICE_NAME.format(
                    dashboard_name=DASHBOARD_NAME),
                'description': cls.TEMPLATE_SERVICE_DESCRIPTION.format(
                    dashboard_name=DASHBOARD_NAME),
                'notes': (
                    cls.TEMPLATE_SERVICE_NOTES.format(
                        dashboard_name=DASHBOARD_NAME)),
                'dimensions': {
                    "microservice": "pumpwood-streamlit-dashboard",
                    "dashboard_name": DASHBOARD_NAME}})
        except Exception as e:
            msg = "Error when registering service: {service_url}"
            logger.error(msg, service_url=SERVICE_URL)
            raise e

        try:
            route_object = {
                "model_class": "KongRoute",
                "service_id": service_object["pk"],
                "route_url": ROUTE_URL,
                "route_name": cls.TEMPLATE_ROUTE_NAME.format(
                    dashboard_name=DASHBOARD_NAME),
                "route_type": "datavis",
                "description": cls.TEMPLATE_ROUTE_DESCRIPTION.format(
                    dashboard_name=DASHBOARD_NAME),
                "notes": (
                    cls.TEMPLATE_ROUTE_NOTES.format(
                        dashboard_name=DASHBOARD_NAME)),
                "dimensions": {
                    "microservice": "pumpwood-streamlit-dashboard",
                    "dashboard_name": DASHBOARD_NAME},
                "icon": None,
                "extra_info": {}}
            microservice.save(route_object)
        except Exception as e:
            msg = "Error when registering route: {route_url}"
            logger.error(msg, route_url=ROUTE_URL)
            raise e
