import unittest
from unittest.mock import MagicMock, call, patch
from urllib.error import HTTPError, URLError

from scripts.territory_chart import request_bytes


URL = "https://example.org/daily.geojson"


@patch("scripts.territory_chart.sleep")
@patch("scripts.territory_chart.urllib.request.urlopen")
class DownloadTests(unittest.TestCase):
    def test_recovers_after_temporary_failures(self, urlopen, sleep):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b"data"
        urlopen.side_effect = [
            HTTPError(URL, 503, "Backend.max_conn reached", {}, None),
            URLError("connection reset"),
            response,
        ]
        self.assertEqual(request_bytes(URL), b"data")
        self.assertEqual(sleep.call_args_list, [call(5), call(10)])

    def test_missing_file_is_reported_immediately(self, urlopen, sleep):
        urlopen.side_effect = HTTPError(URL, 404, "Not Found", {}, None)
        with self.assertRaises(HTTPError) as caught:
            request_bytes(URL)
        self.assertEqual(caught.exception.code, 404)
        urlopen.assert_called_once()
        sleep.assert_not_called()

    def test_persistent_failure_stops_after_five_attempts(self, urlopen, sleep):
        urlopen.side_effect = TimeoutError("timed out")
        with self.assertRaises(TimeoutError):
            request_bytes(URL)
        self.assertEqual(urlopen.call_count, 5)
        self.assertEqual(sleep.call_args_list, [call(5), call(10), call(20), call(40)])
