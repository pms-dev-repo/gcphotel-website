import unittest
from unittest.mock import patch
import server


class ContactTests(unittest.TestCase):
    def setUp(self):
        server.pending.clear()
        server.attempts.clear()
        self.client = server.app.test_client()
        self.headers = {"Origin": "https://gcphotel.net"}
        self.data = dict(first="Alex", last="Test", email="qa+test@example.com",
                         company="GCP Hotel", message="<hello>\n&", page="/",
                         modules=["Guest Letters", "Guest SMS"])
        mock = patch("server.smtplib.SMTP")
        self.smtp = mock.start().return_value
        self.addCleanup(mock.stop)
        self.smtp.send_message.return_value = {}
        env = patch.dict(server.os.environ, WEBSITE_SMTP_PASSWORD="unit-test")
        env.start()
        self.addCleanup(env.stop)

    def post(self, **updates):
        return self.client.post("/api/contact", headers=self.headers,
                                json={**self.data, **updates}).status_code

    def test_routes_mail(self):
        for path, theme in server.PAGES.items():
            self.assertEqual(self.client.get(path).status_code, 200)
            self.assertEqual(self.post(page=path, company=theme+path), 200)
            call = self.smtp.send_message.call_args
            msg = call.args[0]
            self.assertEqual(call.kwargs["to_addrs"], [server.MAILBOX])
            self.assertEqual(msg["From"], server.MAILBOX)
            self.assertEqual(msg["To"], server.MAILBOX)
            self.assertEqual(msg["Reply-To"], self.data["email"])
            self.assertEqual(msg["Subject"], "GCP Website — New Customer Inquiry")
            plain, rich = [part.get_content() for part in msg.iter_parts()]
            self.assertIn(theme.title(), plain)
            self.assertIn("Source Page: "+path, plain)
            self.assertIn("&lt;hello&gt;", rich)
            for item in self.data["modules"]:
                self.assertIn(item, plain)
        self.assertEqual(self.smtp.starttls.call_count, 4)

    def test_invalid(self):
        for inputs in [dict(website="spam"), dict(subject="x"), dict(to="x"),
                       dict(email="a@b"), dict(email="a@b.com\r\nBcc:x"),
                       dict(message=" "), dict(company="x"*141), dict(modules=["bogus"]),
                       dict(phone="bad"), dict(page="//"), dict(properties="-3")]:
            self.assertEqual(self.post(**inputs), 400)
        self.assertEqual(self.post(message="a"*25000), 413)
        self.headers["Origin"] = "https://example.com"
        self.assertEqual(self.post(), 403)
        self.smtp.send_message.assert_not_called()

    def test_rejection_retry_and_duplicate(self):
        self.smtp.send_message.return_value = {"rejected": 1}
        self.assertEqual(self.post(), 503)
        self.smtp.send_message.return_value = {}
        self.assertEqual(self.post(), 200)
        self.assertEqual(self.post(page="/connected/"), 409)
        self.assertEqual(self.smtp.send_message.call_count, 2)

    def test_limits(self):
        for number in range(5):
            self.assertEqual(self.post(message=str(number)), 200)
        self.assertEqual(self.post(), 429)

    def test_timeout(self):
        self.smtp.login.side_effect = TimeoutError
        self.assertEqual(self.post(), 503)
        self.smtp.send_message.assert_not_called()
