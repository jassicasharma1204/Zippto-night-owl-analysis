import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import *
S=getSampleStyleSheet(); S['BodyText'].fontSize=9; S['BodyText'].leading=12; S['Code'].fontSize=6.5; S['Code'].leading=8; S['Code'].leftIndent=0
P=lambda t,s='BodyText':Paragraph(t,S[s]); H=lambda t:P(t,'Heading2')
def T(rows,w=None):
    t=Table([[P(str(c)) for c in r] for r in rows],colWidths=w,repeatRows=1)
    t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.4,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8e8f0')),('VALIGN',(0,0),(-1,-1),'TOP')])); return t
def doc(f,s): SimpleDocTemplate(f,pagesize=A4,leftMargin=40,rightMargin=40,topMargin=36,bottomMargin=36).build(s)
memo=[P('CFO memo: Night Owl (28 Sep to 22 Nov 2026)','Title'),
P('<b>Decision: do not continue nights in their current form, and do not expand.</b> End free night delivery now. Charge Rs 25 everywhere. Keep nights in Bengaluru and Mumbai, cut Gurugram and Hyderabad from 4 night stores to 2 each, and review after 8 weeks. Close any city that is not covering its store cost.'),
H('Evidence'),
P('<b>1. Nights lose money today.</b> Contribution is Rs -21.52 per night order against Rs +97.17 by day, about Rs 6.3 lakh lost in 8 weeks. Before store cost a night order earns money; the Rs 2,300 store-night cost (about Rs 70 per order) turns it negative. Hyderabad (Rs -52) and Gurugram (Rs -51) are far worse than Mumbai (Rs -9) and Bengaluru (Rs -2).'),
P('<b>2. Free delivery buys a habit that fades.</b> It raised night orders per user 14.9% overall, but the weekly lift fell from 37% in week 9 to 0% in week 16. It did not significantly change conversion or AOV. It cut night variable margin per user by 31%.'),
P('<b>3. The underlying habit is real but modest.</b> 85.7% of night customers ordered at night 2+ times. The fee-paying control group held 0.079 to 0.085 night orders per user per week for 8 weeks. Only 21% of users ordered at night, and their day ordering matched everyone else\'s.'),
H('What the plan is worth'),
P('At control-group demand (weeks 13-16), per store-night after store cost: Bengaluru Rs +279, Mumbai Rs +66 (4 stores); Gurugram Rs +329, Hyderabad Rs +494 (2 stores). That is about Rs +3,000 per night in total, against an average loss of about Rs 11,300 a night since launch.'),
H('Risks'),
P('<b>Thin margin.</b> If refunded GMV is also deducted in full from revenue, night contribution is about Rs -34 per order and Bengaluru and Mumbai would not break even under the plan. Confirm the refund accounting and fix night refunds (2.72% vs 1.81% by day).'),
P('<b>Consolidation is an assumption.</b> Two stores must keep at least 88% (Gurugram) and 82% (Hyderabad) of demand, with longer delivery distances. Test it before committing.'),
P('<b>Short history.</b> 8 weeks, one season, one Rs 25 price. Control users may behave differently once nobody gets free delivery. Store cost is treated as fully avoidable when a store closes at night.')]
doc('report/cfo_memo.pdf',memo)
e=pd.read_csv('outputs/experiment.csv'); wk=pd.read_csv('outputs/weekly_lift.csv'); ue=pd.read_csv('outputs/unit_economics.csv'); b=pd.read_csv('outputs/balance.csv')
fmt=lambda x:f'{x:.3f}' if abs(x)<1 else f'{x:,.2f}'
s=[P('Zippto Night Owl: analysis report','Title'),H('M1. Data quality'),
T([['Issue','Rows affected','Fix'],['Duplicate order_id (only 1,133 are exact copies; the rest differ in timestamp format, source or city spelling)','3,702','Convert to IST first, keep one row per order_id (pairs agree on the instant)'],
['City spellings (13 variants for 4 cities; e.g. Bombay, BLR, trailing spaces)','102,359 raw','lower + trim + mapping'],
['legacy_pos stamps UTC (Z suffix), app stamps IST','102,224 raw','Add 5 h 30 m to legacy_pos'],['Test orders (C_TEST_QA, GMV Rs 1)','917 raw; 900 after dedup','Removed'],
['Refunds as negative rows, id suffix -R','10,128 raw; 10,005 after dedup','Strip suffix, join to the delivered order, use its date and hour'],['Cancelled orders','8,793 raw','Excluded']],[240,90,185]),Spacer(1,6),
T([['Stage','Rows'],['Raw','340,249'],['After dedup','336,547'],['After removing tests','335,647'],['Delivered orders (one row each)','316,981']],[200,90]),
H('M2. Unit economics (Rs per order, since launch)'),P('Net revenue = 22% of (GMV - discount) + delivery fee (cost sheet definition; refunds not deducted). Store cost is Rs 2,300 per night-enabled store per night (16 stores x 56 nights); every store-night had at least one order. <b>Night orders are margin-negative: -21.52.</b> With refunds deducted in full: night about -34, day about 87.'),
T([['City','Band','Orders','Net rev','Rider','Pack','Store','CM']]+[[r.city,r.band,f'{r.orders:,}']+[f'{v:.1f}' for v in (r.net_rev,r.rider,r.packaging,r.store,r.cm)] for r in ue.itertuples()]),
H('M4. Experiment readout'),P(f'Assignment: 21,098 free delivery and 20,902 control (sample ratio test p=0.34). City mix and pre-launch orders are balanced. Tenure differs by 3 days (p=0.009), about 1% and too small to plausibly explain the effects; not adjusted for. Intention-to-treat per assigned user; AOV uses a user-clustered delta method. 95% normal-approximation intervals; p-values are not corrected for multiple tests.'),
T([['Metric','Free','Control','Difference (95% CI)','Lift','p']]+[[r.metric,fmt(r.free),fmt(r.control),f'{fmt(r.diff)} ({fmt(r.ci_low)} to {fmt(r.ci_high)})',f'{r.lift_pct:+.1f}%',f'{r.p:.3g}'] for r in e.itertuples()],[135,55,55,150,50,70]),
Spacer(1,6),P('<b>Novelty effect: yes.</b> Weekly night-order lift declines (linear trend p=0.002). Store cost is fixed, so the incremental effect on margin is the variable margin.'),
T([['Week','Lift','p']]+[[r.metric,f'{r.lift_pct:+.1f}%',f'{r.p:.3g}'] for r in wk.itertuples()],[60,70,80]),
H('Bonus: habit and forecast'),P('Night users placed 3.44 day orders each after launch, others 3.44 (3.45 and 3.40 before). Free delivery did not significantly change day orders. No sign of a day-time halo or of cannibalisation; the first comparison is self-selected, not causal.'),
P('4-week forecast (23 Nov to 20 Dec), assuming the fee returns and all 4 cities keep current stores: about 13,760 night orders (Bengaluru 4,770, Mumbai 4,150, Hyderabad 2,440, Gurugram 2,400). City x weekday average; holdout error on weeks 15-16 was 5.1% on daily totals. No trend or holiday effects. Daily values: outputs/night_forecast.csv.'),
H('M7. AI judgment'),P('AI (Claude) wrote the SQL, statistics, dashboard and drafts. <b>Checks run:</b> row counts reconciled at each cleaning stage; duplicate pairs verified to agree after time conversion; refunds verified to match a delivered order and never exceed it; delivered orders, night share, night AOV, night margin and night refund rate recomputed separately in pandas, with matching results.'),
P('<b>Where it was wrong:</b> the first cleaning script removed test orders before removing duplicates, which would have reported 3,685 duplicates instead of 3,702, because 17 duplicate rows are test orders. The order of the steps was changed. A related trap: exact full-row matching finds only 1,133 duplicates.'),
PageBreak(),H('M3. The 12 questions')]
ans=open('outputs/answers.md').read().split('## Q')[1:]
for a in ans:
    n=a.split('\n')[0]; sql=a.split('```sql\n')[1].split('\n```')[0]; out=a.split('```\n')[-2]
    import textwrap
    wrap=lambda t:'\n'.join(textwrap.fill(l,120,subsequent_indent='    ') for l in t.split('\n'))
    s+=[P(f'Q{n}','Heading3'),Preformatted(out.rstrip(),S['Code']),Spacer(1,3),Preformatted(wrap(sql),S['Code'])]
doc('report/report.pdf',s)
