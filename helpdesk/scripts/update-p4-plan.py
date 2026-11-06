"""Update the single plan only after a task's JUnit acceptance passes."""
import sys,re,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
task,xml,note=sys.argv[1:]
p=ROOT.parent/'research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md'
suites=list(ET.parse(ROOT/xml).getroot().iter('testsuite'))
assert suites and all(int(s.get('failures','0'))==int(s.get('errors','0'))==int(s.get('skipped','0'))==0 for s in suites)
s=p.read_text(encoding='utf-8')
lines=s.splitlines()
for i,line in enumerate(lines):
 if line.startswith('| '+task+' |'):
  fields=line.split('|'); fields[-2]=' DONE — '+note+'; [MySQL tests](../helpdesk/'+xml+') '; lines[i]='|'.join(fields)
s='\n'.join(lines)+'\n'
count=sum(bool(re.match(r'\| P\d+-\d+ \|.*\| DONE',line)) for line in lines)
s=re.sub(r'\| Đầu việc lõi có bằng chứng DONE trong kế hoạch này \|[^\n]+',f'| Đầu việc lõi có bằng chứng DONE trong kế hoạch này | {count}/51 — giữ 18 DONE P0–P3, thêm P4 đã nghiệm thu | Bằng chứng từng task ở mục P4 |',s)
marker='Ví dụ cách ghi đúng:'
entry=f'| 06/11/2026 — triển khai {task} | {task} | {note} | — | [JUnit](../helpdesk/{xml}) | Giữ NLP-QUAL-01/ENGINE-QUAL-01; chưa chạy P5; DB cũ chưa có kết nối | Tiếp tục task P4 theo thứ tự; dừng trước P5 |\n\n'
s=s.replace(marker,entry+marker)
p.write_text(s,encoding='utf-8')
print(task,'DONE',count,'/51')
