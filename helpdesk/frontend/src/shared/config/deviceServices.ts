// Intake values remain the accepted Vietnamese labels. Search uses a short literal keyword.
export const deviceServices = [
  { label: 'Cổng Ethernet / mạng LAN', keyword: 'LAN' },
  { label: 'VPN công ty', keyword: 'VPN' },
  { label: 'DNS / phân giải tên', keyword: 'DNS' },
  { label: 'Internet / proxy', keyword: 'Internet' },
  { label: 'Máy tính / thiết bị ngoại vi', keyword: 'máy tính' },
  { label: 'Máy in', keyword: 'máy in' },
  { label: 'Windows / driver', keyword: 'driver' },
  { label: 'Ứng dụng / phần mềm', keyword: 'phần mềm' },
  { label: 'Tài khoản / đăng nhập', keyword: 'tài khoản' },
  { label: 'Quyền truy cập', keyword: 'quyền' },
  { label: 'Email / Outlook', keyword: 'Email' },
  { label: 'Teams / lịch họp', keyword: 'Teams' },
  { label: 'Wi-Fi', keyword: 'Wi-Fi' },
  { label: 'Tôi chưa rõ', keyword: '' },
];
export const deviceServiceOptions = deviceServices.map(({ label }) => ({ value: label, label }));
