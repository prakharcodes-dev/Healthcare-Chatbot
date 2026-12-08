"""Application-scoped service container for the Flask modular monolith."""
from dataclasses import dataclass
from typing import List, Tuple


@dataclass
class ServiceRegistry:
    diseases: List[dict]
    matcher: object
    chat_history: object
    notifications: object
    health_logs: object
    notification_records: object
    suggestion_catalog: Tuple[Tuple[str, ...], Tuple[str, ...]] = ()

    def __post_init__(self):
        symptoms = {
            symptom.casefold()
            for disease in self.diseases
            for symptom in disease.get('symptoms', [])
            if isinstance(symptom, str) and symptom.strip()
        }
        names = {
            disease['disease'].casefold()
            for disease in self.diseases
            if isinstance(disease.get('disease'), str) and disease['disease'].strip()
        }
        self.suggestion_catalog = (tuple(sorted(symptoms)), tuple(sorted(names)))


def get_services(app):
    return app.extensions['medvitals']
