"""Read-only service facets over legacy ticket text; independent from NLP policy."""
from enum import Enum
import re
from app.modules.tickets.similarity import plain

class ServiceFilter(str, Enum):
    LAN = 'Cổng Ethernet / mạng LAN'
    VPN = 'VPN công ty'
    DNS = 'DNS / phân giải tên'
    INTERNET = 'Internet / proxy'
    HARDWARE = 'Máy tính / thiết bị ngoại vi'
    PRINTER = 'Máy in'
    WINDOWS = 'Windows / driver'
    SOFTWARE = 'Ứng dụng / phần mềm'
    ACCOUNT = 'Tài khoản / đăng nhập'
    ACCESS = 'Quyền truy cập'
    EMAIL = 'Email / Outlook'
    TEAMS = 'Teams / lịch họp'
    WIFI = 'Wi-Fi'

MARKERS = {
    ServiceFilter.LAN: ('ethernet', 'lan', 'cap mang', 'cong mang', 'day mang'),
    ServiceFilter.VPN: ('vpn',),
    ServiceFilter.DNS: ('dns', 'phan giai ten'),
    ServiceFilter.INTERNET: ('internet', 'proxy'),
    ServiceFilter.HARDWARE: ('may tinh', 'laptop', 'chuot', 'ban phim', 'man hinh', 'o cung', 'thiet bi ngoai vi'),
    ServiceFilter.PRINTER: ('may in', 'printer', 'ket giay', 'in mo', 'hop muc'),
    ServiceFilter.WINDOWS: ('windows', 'driver', 'bsod', 'man hinh xanh'),
    ServiceFilter.SOFTWARE: ('ung dung', 'phan mem', 'excel', 'word', 'office', 'powerpoint'),
    ServiceFilter.ACCOUNT: ('tai khoan', 'dang nhap', 'mat khau', 'login'),
    ServiceFilter.ACCESS: ('quyen truy cap', 'phan quyen', 'access denied', 'permission denied', 'khong co quyen'),
    ServiceFilter.EMAIL: ('email', 'e mail', 'outlook', 'outbox', 'hop thu', 'gui thu', 'nhan thu'),
    ServiceFilter.TEAMS: ('teams', 'lich hop', 'cuoc hop', 'meeting'),
    ServiceFilter.WIFI: ('wifi', 'wlan', 'wireless', 'mang khong day'),
}
GENERIC = {ServiceFilter.HARDWARE, ServiceFilter.SOFTWARE, ServiceFilter.ACCOUNT, ServiceFilter.WINDOWS}

def service_groups(title: str, description: str) -> set[ServiceFilter]:
    text = re.sub(r'\bwi[ -]?fi\b', 'wifi', plain(title + ' ' + description))
    text = ' ' + ' '.join(re.findall(r'[a-z0-9]+', text)) + ' '
    groups = {group for group, markers in MARKERS.items()
              if any(' ' + marker + ' ' in text for marker in markers)}
    # A generic device/application mention is not a separate incident family:
    # "máy tính không kết nối Wi-Fi" belongs to Wi-Fi, not all computer repairs.
    specific = groups - GENERIC
    return specific or groups

def matches_service(title: str, description: str, service: ServiceFilter) -> bool:
    return service in service_groups(title, description)
