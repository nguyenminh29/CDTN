import unittest
from core_confirmation import decide, apply_confirmation


class ConfirmationTests(unittest.TestCase):
    def test_safety_blockers_preserved(self):
        for reason in ('CRITICAL', 'MAPPING_GAP', 'POSSIBLE_MULTI_ISSUE', 'URGENCY_CONFLICT'):
            with self.subTest(reason=reason):
                base = {'reasons': [reason, 'LOW_SCORE'], 'normal_dispatch_eligible': False}
                result = apply_confirmation(base, '', 'Máy in', 'Máy in bị kẹt giấy', {})
                self.assertFalse(result['normal_dispatch_eligible'])
                self.assertIn(reason, result['reasons'])

    def test_five_reported_cases(self):
        cases = [
            ('Máy in', 'Không nhận lệnh từ máy tính nhưng vẫn tự in được trang test.', 'PRINT_DEVICE'),
            ('Quyền truy cập', 'Cần quyền chỉnh sửa thư mục dự án, đã có quản lý phê duyệt.', 'ACCESS_PERMISSION'),
            ('Ứng dụng / phần mềm', 'Ứng dụng quản lý bán hàng bị treo khi xuất báo cáo.', 'APP_SUPPORT'),
            ('Email / Outlook', 'Outlook không đồng bộ email mới, điện thoại vẫn nhận được.', 'EMAIL_SERVICE'),
            ('VPN công ty', 'VPN báo chứng chỉ hết hạn khi bấm kết nối.', 'VPN_ACCESS')]
        for service, symptom, task in cases:
            with self.subTest(task=task):
                self.assertEqual(decide('Em chưa mô tả đủ.', service, symptom)['task'], task)

    def test_selection_without_symptom(self):
        self.assertIsNone(decide('', 'Máy in', 'Máy in ở phòng kế toán')['task'])

    def test_healthy(self):
        self.assertIsNone(decide('', 'Máy in', 'Máy in vẫn hoạt động bình thường, không có lỗi')['task'])

    def test_expiry_negation(self):
        self.assertIsNone(decide('', 'VPN công ty', 'Chứng chỉ chưa hết hạn, không có lỗi')['task'])

    def test_permission_negation(self):
        self.assertIsNone(decide('', 'Quyền truy cập', 'Không cần cấp quyền, tôi chỉ hỏi quyền là gì')['task'])

    def test_wrong_service(self):
        self.assertIsNone(decide('', 'Máy in', 'Tài khoản không đăng nhập được')['task'])

    def test_changed_original_problem(self):
        self.assertIsNone(decide('Tài khoản không đăng nhập được', 'Máy in', 'Máy in bị kẹt giấy')['task'])

    def test_independent_issues(self):
        self.assertIsNone(decide('', 'Máy in', 'Máy in bị kẹt; tài khoản bị khóa')['task'])

    def test_unknown(self):
        self.assertIsNone(decide('', 'Tôi chưa rõ', 'Tôi chưa biết lỗi ở đâu')['task'])

    def test_uncertainty(self):
        self.assertIsNone(decide('', 'Máy in', 'Chưa rõ máy in hay driver gây lỗi')['task'])

    def test_negated_context_and_fault(self):
        self.assertEqual(decide('', 'Máy in', 'Máy in không in được nhưng máy tính vẫn hoạt động tốt')['task'], 'PRINT_DEVICE')

    def test_request_other_wording(self):
        self.assertEqual(decide('', 'Quyền truy cập', 'Nhờ bổ sung quyền đọc thư mục đã được duyệt')['task'], 'ACCESS_PERMISSION')

    def test_personal_preference_is_not_failure(self):
        self.assertIsNone(decide('', 'Máy in', 'Tôi không thích máy in màu này')['task'])

    def test_no_request_to_grant_permission(self):
        self.assertIsNone(decide('', 'Quyền truy cập', 'Tôi không muốn cấp quyền cho người khác')['task'])

    def test_unrelated_complaint(self):
        self.assertIsNone(decide('', 'Máy in', 'Tiền điện tháng này bị tính cao')['task'])


if __name__ == '__main__':
    unittest.main()
