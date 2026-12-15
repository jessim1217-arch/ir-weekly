"""Read the rendered contents of the public International Forum issue."""
from playwright.sync_api import sync_playwright
import re
def read_issue(year,n):
 link=f'https://gjlt.publish.founderss.cn/zh/issue/{year}/{n}/'
 with sync_playwright() as pw:
  browser=pw.chromium.launch(channel='chrome',headless=True)
  try:
   page=browser.new_page()
   page.goto(link,wait_until='domcontentloaded',timeout=32000)
   page.wait_for_selector('a[href*="/article/doi/"]',timeout=20000)
   page.wait_for_timeout(2500)
   text=page.locator('body').inner_text()
   anchors=page.eval_on_selector_all('a[href*="/article/doi/"]','aa=>aa.map(a=>[a.innerText,a.href])')
  finally:browser.close()
 result=[]
 for t,by,doi,abstract in re.findall(r'([^\n]+)\n([^\n]+)\n'+str(year)+r', \d+\('+str(n)+r'\): [^\n]*?DOI: ([^\n]+)\n摘要：(.+?)(?=\n关键词|\n引用|\nPDF|\n全文)',text,re.S):
  doi=doi.strip()
  if not re.fullmatch(r'10\.13549/[\w./-]+',doi):continue
  t=next((title.strip() for title,u in anchors if doi in u and title.strip() and not title.startswith('<')),re.split(' AI导读| 译',t)[0])
  result.append(('https://gjlt.publish.founderss.cn/zh/article/doi/'+doi+'/',t,by,abstract.strip(),link))
 return result
