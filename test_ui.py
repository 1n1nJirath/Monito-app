"""UI, Security, and Chain-Ordering tests for Monito app.py."""

import sys
import unittest
from unittest.mock import MagicMock

import pandas as pd


def _import_app_with_mocks():
    mock_st = MagicMock()
    mock_st.secrets = {
        "app": {"spreadsheet_url": "https://docs.google.com/spreadsheets/d/mock_url"},
        "ADMIN_BOOTSTRAP_PASSWORD": "mock_password",
        "gcp_service_account": '{"client_email":"bot@test.iam.gserviceaccount.com","private_key":"k"}',
    }
    mock_st.session_state = {}
    mock_st.query_params = {}
    mock_st.cache_resource = lambda fn: fn
    mock_st.cache_data = lambda **kwargs: (lambda fn: fn)
    mock_st.columns.side_effect = lambda spec: [
        MagicMock() for _ in range(spec if isinstance(spec, int) else len(spec))
    ]
    mock_st.tabs.side_effect = lambda labels: [MagicMock() for _ in labels]

    # Mock gspread spreadsheet & worksheets
    ws_master = MagicMock()
    ws_master.get_all_values.return_value = [
        ["Name", "Dept", "Year", "DOB", "Role", "Food_Restriction", "Favorites", "Note_To_Monito"],
        ["ก", "Com", "1", "01012005", "Camper", "แพ้ถั่ว\n\nห้ามกุ้ง", "ชานม & <เค้ก>", "\n\n".join([f"บรรทัด {i}" for i in range(1, 25)])],
        ["ข", "Com", "2", "02022005", "Camper", "", "กาแฟ", ""],
        ["ค", "Bio", "3", "03032005", "Staff", "-", "", ""],
        ["ง", "Geo", "4", "04042005", "Staff", "", "", ""],
    ]
    ws_result = MagicMock()
    ws_result.get_all_values.return_value = [
        ["Name", "Dept", "Year", "Monito", "Viewed_At", "Device_Token"],
        ["ก#1 Com", "Com", "1", "ค#3 Bio", "", ""],
        ["ค#3 Bio", "Bio", "3", "ง#4 Geo", "", ""],
        ["ง#4 Geo", "Geo", "4", "ข#2 Com", "", ""],
        ["ข#2 Com", "Com", "2", "ก#1 Com", "", ""],
    ]
    ws_config = MagicMock()
    ws_config.get_all_values.return_value = [
        ["Key", "Value"],
        ["event_name", "Test Camp"],
    ]

    mock_sh = MagicMock()
    mock_sh.worksheet.side_effect = lambda name: {
        "รายชื่อ": ws_master,
        "ผลจับฉลาก": ws_result,
        "ตั้งค่า": ws_config,
    }[name]

    mock_gspread = MagicMock()
    mock_gspread.WorksheetNotFound = type("WorksheetNotFound", (Exception,), {})
    mock_gspread.authorize.return_value.open_by_url.return_value = mock_sh

    sys.modules["streamlit"] = mock_st
    sys.modules["extra_streamlit_components"] = MagicMock()
    sys.modules["gspread"] = mock_gspread
    sys.modules["gspread_formatting"] = MagicMock()
    sys.modules["google.oauth2.service_account"] = MagicMock()

    if "app" in sys.modules:
        del sys.modules["app"]
    import app
    return app, mock_st


class TestMonitoAuditedApp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app, cls.mock_st = _import_app_with_mocks()

    def test_verify_admin_auth_blocks_empty_password(self):
        # Empty bootstrap password must NEVER allow empty login
        self.assertFalse(self.app.verify_admin_auth("", {}, bootstrap_pwd=""))
        self.assertFalse(self.app.verify_admin_auth("", {}, bootstrap_pwd="secret"))
        self.assertTrue(self.app.verify_admin_auth("secret", {}, bootstrap_pwd="secret"))

    def test_clear_player_state_blanks_inputs(self):
        self.mock_st.session_state.update({
            "verified_user": "ก#1 Com",
            "verified_until": 9999999999.0,
            "player_name_select": "ก#1 Com",
            "player_dob_input": "01012005",
        })
        self.app.clear_player_state()
        self.assertNotIn("verified_user", self.mock_st.session_state)
        self.assertNotIn("verified_until", self.mock_st.session_state)
        self.assertEqual(self.mock_st.session_state["player_name_select"], "")
        self.assertEqual(self.mock_st.session_state["player_dob_input"], "")

    def test_buddy_card_three_boxes_and_long_note(self):
        card = self.app.build_buddy_card_html(
            "ก#1 Com",
            self.app.name_to_label,
            self.app.master_profile_lookup,
        )
        self.assertNotIn("\n", card)
        self.assertIn("allergy-box", card)
        self.assertIn("fav-box", card)
        self.assertIn("note-box", card)
        self.assertIn("note-scroll-box", card)
        self.assertIn("ชานม &amp; &lt;เค้ก&gt;", card)
        self.assertIn("บรรทัด 1", card)
        self.assertIn("บรรทัด 24", card)
        self.assertLess(card.index("allergy-box"), card.index("fav-box"))
        self.assertLess(card.index("fav-box"), card.index("note-box"))

    def test_order_pairs_by_chain_giver_and_target(self):
        pairs = {"ก": "ค", "ข": "ก", "ค": "ง", "ง": "ข"}
        rows_giver = self.app.order_pairs_by_chain(
            pairs, ["ข", "ง", "ก", "ค"], start_person="ก", start_mode="giver"
        )
        self.assertEqual([(r[2], r[3]) for r in rows_giver], [("ก", "ค"), ("ค", "ง"), ("ง", "ข"), ("ข", "ก")])

        rows_target = self.app.order_pairs_by_chain(
            pairs, ["ข", "ง", "ก", "ค"], start_person="ค", start_mode="target"
        )
        self.assertEqual([(r[2], r[3]) for r in rows_target], [("ก", "ค"), ("ค", "ง"), ("ง", "ข"), ("ข", "ก")])

    def test_splice_out_and_insert_cycle(self):
        df_res = pd.DataFrame([
            {"Name": "A", "Dept": "X", "Year": "1", "Monito": "B", "Viewed_At": "10:00", "Device_Token": "t1"},
            {"Name": "B", "Dept": "X", "Year": "1", "Monito": "C", "Viewed_At": "", "Device_Token": ""},
            {"Name": "C", "Dept": "X", "Year": "1", "Monito": "D", "Viewed_At": "", "Device_Token": ""},
            {"Name": "D", "Dept": "X", "Year": "1", "Monito": "A", "Viewed_At": "", "Device_Token": ""},
        ])
        df_after, giver, next_t, had_viewed = self.app.splice_out_participant(df_res, "B")
        self.assertEqual((giver, next_t, had_viewed), ("A", "C", True))
        self.assertEqual(len(df_after), 3)
        self.assertEqual(df_after.loc[df_after["Name"] == "A", "Monito"].iloc[0], "C")
        self.assertEqual(df_after.loc[df_after["Name"] == "A", "Viewed_At"].iloc[0], "")

        with self.assertRaises(ValueError):
            self.app.splice_out_participant(df_after, "C")

        df_ins, old_t, c_viewed = self.app.insert_into_cycle(
            df_after, {"Name": "E", "Dept": "Y", "Year": "2"}, after_giver="C"
        )
        self.assertEqual((old_t, c_viewed), ("D", False))
        self.assertEqual(len(df_ins), 4)
        self.assertEqual(df_ins.loc[df_ins["Name"] == "C", "Monito"].iloc[0], "E")
        self.assertEqual(df_ins.loc[df_ins["Name"] == "E", "Monito"].iloc[0], "D")


if __name__ == "__main__":
    unittest.main()
