import json
import os


class MarkerManager:

    def __init__(self):
        self.markers = []

    # =====================================================
    # Aggiunge un marker
    # =====================================================

    def add_marker(
        self,
        marker_type,
        category,
        start,
        end,
        confidence=1.0,
        source="manual"
    ):

        existing_ids = set()

        for marker in self.markers:

            marker_id = marker.get("id")

            if marker_id:
                existing_ids.add(marker_id)


        counter = 1

        while f"m_{counter:06d}" in existing_ids:
            counter += 1

        marker_id = f"m_{counter:06d}"

        marker = {
            "id": marker_id,
            "type": marker_type,
            "category": category,
            "start": start,
            "end": end,
            "confidence": confidence,
            "source": source,
            "status": "active"
        }

        self.markers.append(marker)

        return marker

    # =====================================================
    # Rimuove un marker
    # =====================================================

    def remove_marker(self, marker_id):

        self.markers = [
            marker
            for marker in self.markers
            if marker["id"] != marker_id
        ]

    # =====================================================
    # Restituisce tutti i marker
    # =====================================================

    def get_markers(self):

        return self.markers

    # =====================================================
    # Salva i marker
    # =====================================================

    def save(self, file_path):

        data = {
            "version": 1,
            "markers": self.markers
        }

        with open(
            file_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                data,
                file,
                indent=4,
                ensure_ascii=False
            )

    # =====================================================
    # Carica i marker
    # =====================================================

    def load(self, file_path):

        if not os.path.exists(file_path):
            return False

        with open(
            file_path,
            "r",
            encoding="utf-8"
        ) as file:

            data = json.load(file)

        self.markers = data.get("markers", [])

        return True