from unittest.mock import Mock, patch
from django.test import SimpleTestCase, override_settings
from .services.daraja import DarajaError, normalize_phone, access_token, stk_push


class PhoneNormalizationTests(SimpleTestCase):
    def test_supported_formats(self):
        for raw in ("0712345678", "0112345678", "254712345678", "+254112345678"):
            self.assertTrue(normalize_phone(raw).startswith("254"))

    def test_invalid_phone_rejected(self):
        with self.assertRaises(ValueError): normalize_phone("123")


@override_settings(MPESA_ENVIRONMENT="sandbox", MPESA_CONSUMER_KEY="key", MPESA_CONSUMER_SECRET="secret", MPESA_SHORTCODE="174379", MPESA_PASSKEY="pass", MPESA_CALLBACK_URL="https://example.test/callback", MPESA_TIMEOUT_SECONDS=4, MPESA_TRANSACTION_TYPE="CustomerPayBillOnline", MPESA_ACCOUNT_REFERENCE_PREFIX="TIBA")
class DarajaTests(SimpleTestCase):
    @patch("apps.payments.services.daraja.cache")
    @patch("apps.payments.services.daraja.requests.get")
    def test_oauth_is_cached(self, get, cache):
        cache.get.return_value = None
        response = Mock(); response.json.return_value = {"access_token": "test-token", "expires_in": "3600"}; response.raise_for_status.return_value = None
        get.return_value = response
        self.assertEqual(access_token(), "test-token")
        cache.set.assert_called_once()

    @patch("apps.payments.services.daraja.access_token", return_value="test-token")
    @patch("apps.payments.services.daraja.requests.post")
    def test_stk_payload(self, post, token):
        response = Mock(); response.json.return_value = {"ResponseCode": "0", "CheckoutRequestID": "ws_CO_123"}; response.raise_for_status.return_value = None
        post.return_value = response
        payment = Mock(amount="10.00", phone_number="254712345678", order=Mock(order_number="TQ123"))
        body, result = stk_push(payment)
        self.assertEqual(body["PartyA"], "254712345678")
        self.assertEqual(result["ResponseCode"], "0")

    @override_settings(MPESA_CONSUMER_KEY="")
    def test_missing_config_fails_clearly(self):
        with self.assertRaises(DarajaError): access_token()
