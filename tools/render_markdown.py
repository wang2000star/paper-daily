#!/usr/bin/env python3
"""Render formal reviewed issues only; preserve historical trial reports verbatim."""
import json,os
from pathlib import Path
from validate import validate_review
ROOT=Path(__file__).resolve().parents[1]
TAXONOMY=json.loads((ROOT/'data/arxiv-taxonomy.json').read_text())
def group_label(g):
 t=TAXONOMY['groups'][g];return t.get('name_zh',t['name'])+' · '+t['name']
def category_label(code):
 t=TAXONOMY['category_catalog'][code];return code+' · '+(t.get('name_zh','')+' / ' if t.get('name_zh') else '')+t['name']
def render_paper(p,include_code=False):
 precision=p['public_time_precision']
 time_label=('公告批次（官方规则推定）' if precision=='official_schedule_inferred_from_dated_list' else 'RSS公告批次' if precision=='rss_batch_timestamp' else '来源公开时间') if include_code else ('公告批次（官方规则推定）' if precision=='official_schedule_inferred_from_dated_list' else '已核来源公开时间')
 precision_label={'official_schedule_inferred_from_dated_list':'依据官方列表与公告安排推定','rss_batch_timestamp':'官方RSS批次时间'}.get(precision,precision) if include_code else precision
 lines=[f"#### {p['title_zh']}",'',f"**原标题：** [{p['title']}]({p['url']})",'',f"**作者：** {'、'.join(p['authors'])}",'',f"**作者与机构简介：** {p['author_intro']}",'']
 lines += ['- '+x for x in p.get('author_institutions',[])]
 lines += ['',f"**arXiv 主分类：** {group_label(p['arxiv_group'])} / {category_label(p['primary_category'])}；**交叉分类：** {'；'.join(category_label(c) for c in p['cross_categories']) or '无'}",'',f"**日期与版本：** {'首次公告' if p.get('first_date_kind')=='announcement' else '首次记录'} {p['first_date'] or '未核实'}；更新 {p['updated_date'] or '未核修订日'}；{p['version']}；{p['publication_status']}。",'',f"**{time_label}：** {p.get('public_at') or '精确时间未确认'}（精度：{precision_label}）；[时间证据]({p['public_time_source']})。"]
 if 'v1_submitted_at' in p:
  lines += ['',f"**arXiv v1 提交时间（UTC）：** {p['v1_submitted_at'] or '未核实具体时间'}；[Submission history]({p.get('v1_submission_evidence',p['url'])})。"]
 if p.get('public_time_range'):
  r=p['public_time_range'];lines += [f"**已证实时间区间：** [{r['start']}, {r['end']})。"]
 if p.get('date_note'):lines+=['**日期说明：** '+p['date_note']]
 if p['eligibility']=='pending':lines+=['**时间待核实：不计入本期确认新增。**',p.get('pending_reason','')]
 if p.get('discovered_via'):lines+=['**发现入口（非发布来源）：** '+'；'.join(f"[{d.get('method',d['index_id'])}]({d['record_url']})" for d in p['discovered_via'])]
 label={'abstract':'摘要级解读','partial':'核心内容局部审阅','full_review':'正文审阅（范围见说明）'}[p['reading_depth']]
 lines += ['',f"**阅读深度：** {label}。{p.get('reading_note','未独立复现或核验完整证明。')}",'',f"- **研究问题：** {p['problem']}",f"- **作者报告的结果：** {p['result']}",f"- **方法：** {p['method']}",f"- **条件与局限：** {p['limitations']}"]
 if p.get('why_selected'):lines+=['- **入选理由（据论文所述贡献）：** '+p['why_selected']]
 if p.get('selection_evidence_limit'):lines+=['- **筛选依据的边界：** '+p['selection_evidence_limit']]
 if p.get('abstract_review'):
  r=p['abstract_review'];lines+=['- **摘要/实质概述实际阅读范围：** '+r['scope']]
 if p.get('substantive_review'):
  r=p['substantive_review'];lines+=['- **实际审阅范围：** '+r['scope'],'- **方法依据：** '+r['method_evidence'],'- **结果依据：** '+r['result_evidence'],'- **条件依据：** '+r['conditions_evidence']]
 if p.get('change_note'):lines+=['- **版本变化：** '+p['change_note']]
 if p.get('affiliation_note'):lines+=['- **机构核验说明：** '+p['affiliation_note']]
 if include_code:
  urls=list(dict.fromkeys(p.get('code_urls',[])+([p['code_url']] if p.get('code_url') else [])))
  lines += ['','**公开代码：** '+('；'.join(f'[代码链接{i+1}]({u})' for i,u in enumerate(urls)) if urls else '未核实公开代码链接')+'。'+p.get('code_status','仅记录所读 arXiv 材料提供的链接，未访问外站核查。')]
 refs=list(dict.fromkeys(p.get('evidence_urls',[])+p.get('affiliation_sources',[])+[p['public_time_source']]))
 lines+=['','**原始证据：** '+'；'.join(f'[来源{i+1}]({u})' for i,u in enumerate(refs)),'']
 return lines
def render(issue,sources,report_path):
 ps=issue['papers'];pending=issue.get('pending_papers',[])
 for p in ps+pending:validate_review(p)
 retrieval=os.path.relpath(ROOT/issue['retrieval_log'],(ROOT/report_path).parent)
 if not ps and not pending and issue.get('screening',{}).get('status')=='complete' and issue['screening']['candidate_count']==0:
  lines=[f"# arXiv 论文日报（AOE）｜{issue['date']}",'',f"**UTC 收录窗口：** {issue['window_start']} 至 {issue['window_end']}，左闭右开。",'']
  if issue.get('window_beijing'):lines += ['**北京时间收录窗口：** '+issue['window_beijing']['label']+'，左闭右开。','']
  lines += ['**确认新增 0 篇；时间待核实 0 篇。**','','## 检索结果','',issue['editorial_note'],'','已核对 arXiv 计算机科学与数学官方公告列表的全部分页及两份 RSS。','',f"[本期检索记录]({retrieval})",'','## 覆盖边界','','- 结论限于本窗口所查 arXiv 计算机科学与数学官方公告，不等于相关学科没有研究进展。','- RSS 日期为来源提供的批次时间，不是独立观测的逐篇首次可访问时间；提交日期未被当作公告日期。','']
  return '\n'.join(lines)
 headline=(f"**确认新公告 {issue.get('confirmed_announcement_count',issue['screening']['candidate_count'])} 篇，完成摘要初筛 {issue['screening']['abstract_screened_count']} 篇，精选 {len(ps)} 篇；另 {issue.get('unconfirmed_announcement_count',len(pending))} 项首次公告时间待核实，未计入。**" if issue.get('window_beijing') else f"**arXiv 确认新增 {len(ps)} 篇；时间待核实 {len(pending)} 篇（另列，不计入新增）。**")
 lines=[f"# arXiv 论文日报（AOE）｜{issue['date']}",'',f"检索窗口：{issue['window_start']} 至 {issue['window_end']}，左闭右开。AOE（UTC−12）已结束自然日。",'',headline,'','**实际阅读范围：** '+issue['editorial_note'],'','研究结论按原作者主张转述；摘要或局部正文阅读不等于完整证明审计、性能复现或安全背书。','','## arXiv 公告与阅读范围','']
 if issue.get('window_beijing'):lines += ['**北京时间收录窗口：** '+issue['window_beijing']['label']+'，左闭右开。','']
 for c in issue['coverage']:
  if c.get('public_display') is True:lines += [c['scope'],c['note'],'']
 lines += [f"[本期检索记录]({retrieval})",'','## arXiv 学科索引','']
 for g in TAXONOMY['groups']:
  count=sum(p['arxiv_group']==g for p in ps)
  if count:lines += [f"- {group_label(g)}：{count} 篇"]
 lines += ['','按官方主分类编排，每篇出现一次；交叉分类单独标注。','']
 if not ps:lines += ['本窗口暂无同时满足完整摘要与公告时间核验要求的确认新增。','']
 for g in TAXONOMY['groups']:
  entries=[p for p in ps if p['arxiv_group']==g]
  if entries:
   lines += [f'## {group_label(g)}','']
   for code in sorted({p['canonical_primary_category'] for p in entries}):
    rows=[p for p in entries if p['canonical_primary_category']==code]
    lines += [f"### {category_label(code)}（{len(rows)} 篇）",'']
    for p in rows:lines+=render_paper(p,include_code=bool(issue.get('window_beijing')))
 if pending:
  lines += ['## 时间待核实（不计入确认新增）','','以下条目已阅读完整摘要或实质研究材料，但 arXiv 公告时间尚不能确认落在本期窗口内。','']
  for p in pending:lines+=render_paper(p,include_code=bool(issue.get('window_beijing')))
 lines += ['## 阅读说明','','- 研究结果按论文作者主张转述；摘要解读或正文阅读不等于独立证明审计与实验复现。','- 作者机构以论文当时署名为准，未核实者已注明。','- arXiv 预印本与已核实的正式发表状态分别标注。','- 新稿统计采用官方公告，同一论文的版本修订不重复计数。','']
 return '\n'.join(lines)
def main():
 sources={s['id']:s['name'] for s in json.loads((ROOT/'data/sources.json').read_text())['sources']}
 manifest=json.loads((ROOT/'data/issues.json').read_text())
 for item in manifest['issues']:
  issue=json.loads((ROOT/item['path']).read_text())
  report=item['report'];(ROOT/report).parent.mkdir(parents=True,exist_ok=True)
  (ROOT/report).write_text(render(issue,sources,report))
if __name__=='__main__':main()
