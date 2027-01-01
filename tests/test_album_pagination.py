import json
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch


def _install_headless_stubs():
    def _mod(name, **attrs):
        if name in sys.modules:
            return sys.modules[name]
        m = types.ModuleType(name)
        for k, v in attrs.items():
            setattr(m, k, v)
        sys.modules[name] = m
        return m

    _mod("gui", Win=type("Win", (), {}), Simpledialog=object, SimpleMessagebox=object)
    _mod("tkinter", END="end")
    _mod("selenium", __path__=[])
    _mod("selenium.webdriver", __path__=[], ActionChains=object, ChromeOptions=object)
    _mod("selenium.webdriver.chrome", __path__=[])
    _mod("selenium.webdriver.chrome.options", Options=object)
    _mod("selenium.webdriver.chrome.service", Service=object)
    _mod("selenium.webdriver.common", __path__=[])
    _mod("selenium.webdriver.common.by", By=object)
    _mod("selenium.webdriver.support", __path__=[], expected_conditions=object)
    _mod("selenium.webdriver.support.wait", WebDriverWait=object)
    _mod("undetected_chromedriver")
    _mod("json5")
    _mod("pyautogui")
    _mod("bs4", BeautifulSoup=object)
    _mod("lxml")
    _mod("webdriver_manager", __path__=[])
    _mod("webdriver_manager.chrome", ChromeDriverManager=object)


_install_headless_stubs()
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import main as qzone_main


def _jsonp(payload: dict) -> str:
    return f"_Callback({json.dumps(payload, ensure_ascii=False)});"


class TestAlbumPagination(unittest.TestCase):
    def _make_zone(self):
        z = object.__new__(qzone_main.QQZonePictures)
        z.gtk = "12345"
        z.uin = "10001"
        z.hostUin = "10001"
        z.url_list = "https://example.com/fcg_list_album_v3"
        z.header = {}
        return z

    def test_sort_mode_paginates_all_66_albums(self):
        all_albums = [{"id": f"alb_{i}", "name": f"Album {i}", "total": 10, "allowAccess": 1} for i in range(66)]

        def fake_get(url, headers=None, params=None):
            start = int((params or {}).get("pageStart", 0))
            chunk = all_albums[start : start + 30]
            next_start = start + len(chunk)
            resp = MagicMock()
            resp.text = _jsonp({
                "code": 0,
                "data": {
                    "albumsInUser": 66,
                    "albumListModeSort": chunk,
                    "nextPageStartModeSort": next_start,
                },
            })
            return resp

        z = self._make_zone()
        with patch.object(qzone_main.requests, "get", side_effect=fake_get) as mock_get:
            res = z.Get_photo_lists()

        self.assertEqual(mock_get.call_count, 3)
        albums = res["data"]["albumListModeSort"]
        self.assertEqual(len(albums), 66)
        self.assertEqual([a["id"] for a in albums], [f"alb_{i}" for i in range(66)])

    def test_class_mode_paginates_and_merges_albums(self):
        pages = {
            0: {
                "code": 0,
                "data": {
                    "albumsInUser": 4,
                    "nextPageStartModeClass": 2,
                    "albumListModeClass": [
                        {"classId": 1, "albumList": [{"id": "a1", "name": "A1"}, {"id": "a2", "name": "A2"}]}
                    ],
                },
            },
            2: {
                "code": 0,
                "data": {
                    "albumsInUser": 4,
                    "nextPageStartModeClass": 4,
                    "albumListModeClass": [
                        {"classId": 1, "albumList": [{"id": "a3", "name": "A3"}, {"id": "a4", "name": "A4"}]}
                    ],
                },
            },
        }

        def fake_get(url, headers=None, params=None):
            start = int((params or {}).get("pageStart", 0))
            resp = MagicMock()
            resp.text = _jsonp(pages[start])
            return resp

        z = self._make_zone()
        with patch.object(qzone_main.requests, "get", side_effect=fake_get) as mock_get:
            res = z.Get_photo_lists()

        self.assertEqual(mock_get.call_count, 2)
        merged = []
        for item in res["data"]["albumListModeClass"]:
            merged.extend(item["albumList"] or [])
        self.assertEqual([a["id"] for a in merged], ["a1", "a2", "a3", "a4"])

    def test_error_response_returns_immediately_without_pagination(self):
        resp = MagicMock()
        resp.text = _jsonp({"code": -3000, "message": "not login"})
        z = self._make_zone()
        with patch.object(qzone_main.requests, "get", return_value=resp) as mock_get:
            res = z.Get_photo_lists()

        self.assertEqual(mock_get.call_count, 1)
        self.assertEqual(res["code"], -3000)


if __name__ == "__main__":
    unittest.main()
