from tests.test_mail_codes import code_client, request_code, send_code


def test_email_mode_uses_single_address_for_code_and_attachment():
    with code_client() as (client, _app, codes, sent):
        result = request_code(client, mode="email", recipient=None)
        assert result.status_code == 200, result.text
        assert codes[0][0] == "reader@example.org"
        sent_response = send_code(
            client, result.json()["challenge_id"], codes[0][1], mode="email", recipient=None
        )
        assert sent_response.status_code == 200, sent_response.text
        assert sent[0][2] == "reader@example.org"
        assert (
            send_code(
                client, result.json()["challenge_id"], codes[0][1], mode="email", recipient=None
            ).status_code
            == 409
        )


def test_kindlemode_validates_target_and_keeps_code_in_readable_mailbox():
    with code_client() as (client, _app, codes, sent):
        assert (
            request_code(client, mode="kindle", recipient="somebody@example.org").status_code == 422
        )
        assert (
            request_code(client, mode="email", recipient="somebody@example.org").status_code == 422
        )
        assert request_code(client, mode="other").status_code == 422
        result = request_code(client, mode="kindle")
        assert result.status_code == 200
        identifier = result.json()["challenge_id"]
        assert codes[0][0] == "reader@example.org"
        assert (
            send_code(client, identifier, codes[0][1], mode="email", recipient=None).status_code
            == 409
        )
        assert send_code(client, identifier, codes[0][1], mode="kindle").status_code == 200
        assert sent[0][2] == "reader@kindle.com"
