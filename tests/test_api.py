def create_sample_request(client):
    response = client.post(
        "/api/requests",
        json={
            "title": "Не работает освещение",
            "description": "Необходимо проверить освещение в аудитории 204.",
            "location": "Корпус А, аудитория 204",
            "priority": "Высокий",
        },
    )
    assert response.status_code == 201
    return response.json()


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["database"] == "available"


def test_create_and_get_repair_request(client):
    created = create_sample_request(client)
    assert created["status"] == "Новая"
    assert created["priority"] == "Высокий"

    response = client.get(f"/api/requests/{created['id']}")
    assert response.status_code == 200
    assert response.json()["title"] == "Не работает освещение"


def test_assign_responsible_person(client):
    request = create_sample_request(client)
    person_response = client.post(
        "/api/responsibles",
        json={"name": "Иван Петров", "role": "Электрик"},
    )
    assert person_response.status_code == 201
    person_id = person_response.json()["id"]

    response = client.patch(
        f"/api/requests/{request['id']}/assign",
        json={"responsible_id": person_id},
    )
    assert response.status_code == 200
    assert response.json()["responsible_id"] == person_id


def test_valid_status_changes_and_history(client):
    request = create_sample_request(client)
    request_id = request["id"]

    in_progress = client.patch(
        f"/api/requests/{request_id}/status",
        json={"status": "В работе", "comment": "Работы начаты"},
    )
    assert in_progress.status_code == 200
    assert in_progress.json()["status"] == "В работе"

    completed = client.patch(
        f"/api/requests/{request_id}/status",
        json={"status": "Выполнена", "comment": "Неисправность устранена"},
    )
    assert completed.status_code == 200
    assert completed.json()["status"] == "Выполнена"

    history = client.get(f"/api/requests/{request_id}/history")
    assert history.status_code == 200
    assert len(history.json()) == 3
    assert history.json()[-1]["new_value"] == "Выполнена"


def test_invalid_status_transition_is_rejected(client):
    request = create_sample_request(client)
    response = client.patch(
        f"/api/requests/{request['id']}/status",
        json={"status": "Выполнена"},
    )
    assert response.status_code == 409
    assert "Недопустимый переход" in response.json()["detail"]


def test_completed_request_cannot_be_reopened(client):
    request = create_sample_request(client)
    request_id = request["id"]
    client.patch(f"/api/requests/{request_id}/status", json={"status": "В работе"})
    client.patch(f"/api/requests/{request_id}/status", json={"status": "Выполнена"})

    response = client.patch(
        f"/api/requests/{request_id}/status",
        json={"status": "В работе"},
    )
    assert response.status_code == 409
