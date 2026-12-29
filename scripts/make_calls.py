"""Generates 20 synthetic expert-call transcripts about a fictional company, Ledgerly (AP automation SaaS).

Every person, company and number here is made up for the demo. Each call is a list of timestamped turns.
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "calls"

CALLS = {
 "C01": ("customer", "Controller, 400-person logistics company", [
   "We moved to Ledgerly last spring. Onboarding took about six weeks, mostly mapping our NetSuite vendors.",
   "Invoice approval used to take nine days on average. Now it is closer to three days.",
   "We pay roughly $48k a year. For what it saves my team, that feels fair.",
   "The biggest gap is multi-entity support. We run two subsidiaries and have to keep two separate Ledgerly workspaces.",
   "I would renew today. Support answers within a few hours, which matters at month end."]),
 "C02": ("customer", "VP Finance, healthcare staffing firm", [
   "We process about 6,000 invoices a month through Ledgerly.",
   "The AI invoice capture reads around 90 percent of fields correctly on the first pass; my team fixes the rest.",
   "PO matching is still weak. Three-way match only works if the PO lines are perfectly clean.",
   "We looked at Paywise too, but their NetSuite sync broke in our pilot.",
   "Price went up 12 percent at renewal and we accepted it, but another increase like that would trigger a review."]),
 "C03": ("customer", "AP Manager, regional manufacturer", [
   "Before Ledgerly we had two full-time clerks keying invoices. Now one person handles the queue.",
   "The approval workflow in Slack is what got our plant managers to actually approve on time.",
   "Implementation was rough. Our Sage Intacct sync failed twice in the first month.",
   "Their support team fixed it, but it cost us a week of late payments.",
   "I would give them an eight out of ten today."]),
 "C04": ("customer", "CFO, 250-person software company", [
   "We chose Ledgerly because it was live in four weeks. Billflow quoted three months.",
   "Our early-payment discounts captured went from almost nothing to about $70k last year.",
   "Reporting is basic. I export to spreadsheets for the board pack every month.",
   "If they shipped real multi-entity, I would expand to our UK entity immediately."]),
 "C05": ("customer", "Director of Accounting, retail chain", [
   "We run 120 stores, so vendor volume is high and the vendor portal saved us a lot of phone calls.",
   "Duplicate invoice detection caught about 40 duplicates in the first quarter.",
   "The mobile approval app crashes on older Android phones our store managers use.",
   "Overall we plan to renew, but we are watching Paywise because they are cheaper per invoice."]),
 "C06": ("customer", "Controller, construction services company", [
   "Lien waivers and retainage are specific to construction, and Ledgerly does not handle them well.",
   "We still use it for standard vendors, about 70 percent of our spend.",
   "Pricing is per invoice above a threshold, which surprised us in our busy season.",
   "I would not recommend it to another construction firm without those features."]),
 "C07": ("customer", "Head of Finance Ops, fintech startup", [
   "We integrated through their API in about two weeks. The API docs are the best in the category.",
   "Close went from eight days to five days after we automated accruals off Ledgerly data.",
   "Security review was easy. They had SOC 2 Type II ready.",
   "Our worry is scale. Their rate limits hit us during month-end batch jobs."]),
 "C08": ("customer", "AP Lead, nonprofit network", [
   "Grant coding is the reason we bought it. Ledgerly lets us split invoices across grants.",
   "We have 35 approvers, many of them part-time volunteers, and the email approvals work for them.",
   "Our spend is small, about $15k a year, and we got a nonprofit discount.",
   "If prices rise much we would have to go back to spreadsheets."]),
 "CH1": ("churned", "Former customer, Controller at a distribution company", [
   "We left Ledgerly after two years. The main reason was a 30 percent price increase at renewal.",
   "We moved to Paywise. Migration took about five weeks.",
   "Honestly Ledgerly's approval workflow was better. Paywise won on price.",
   "Ledgerly never offered a multi-year discount to keep us."]),
 "CH2": ("churned", "Former customer, Finance Manager at a property management firm", [
   "Our Sage Intacct sync kept failing and invoices posted twice.",
   "Support was polite but it took them six weeks to find the root cause.",
   "By then we had already signed with Billflow.",
   "I liked the product when it worked. Integrations were the problem."]),
 "CH3": ("churned", "Former customer, VP Finance at a media company", [
   "We needed multi-entity across five legal entities and Ledgerly could not do it.",
   "They told us it was on the roadmap for two years in a row.",
   "We switched to an ERP-native AP module instead of a separate tool.",
   "I think they will lose more mid-market companies that grow into multiple entities."]),
 "CP1": ("competitor", "Senior Sales Director, Paywise", [
   "When we compete with Ledgerly, we win about 40 percent of deals.",
   "We win on price. We are typically 20 to 25 percent cheaper per invoice.",
   "We lose when the buyer cares about approval workflow and Slack integration. Ledgerly is stronger there.",
   "Their weak spot is multi-entity. We lead with it in every mid-market deal."]),
 "CP2": ("competitor", "Head of Partnerships, Billflow", [
   "Billflow sells mostly to companies on Sage Intacct and Microsoft Dynamics.",
   "Ledgerly's NetSuite integration is the best in the market. We do not try to beat them there.",
   "Our implementation takes about three months because we customize heavily.",
   "We see Ledgerly mostly in companies under 1,000 employees."]),
 "CP3": ("competitor", "Former Account Executive at Ledgerly, now at a competitor", [
   "Ledgerly's net revenue retention was around 115 percent when I left last year.",
   "Most expansion came from adding invoice volume, not new modules.",
   "Sales cycles in the mid-market were about four months.",
   "The product team was stretched. Multi-entity kept getting pushed back."]),
 "CP4": ("competitor", "Product Manager, ERP vendor AP module", [
   "ERP vendors are adding native AP automation, which is the long-term threat to standalone tools.",
   "Our AP module is bundled, so for many customers it looks free.",
   "Standalone tools like Ledgerly still win on user experience and approvals.",
   "In two or three years the basic invoice capture features will be table stakes."]),
 "E01": ("expert", "Independent AP automation consultant", [
   "The mid-market AP automation market is roughly $3 billion in the US and growing about 12 percent a year.",
   "AI invoice capture is becoming a commodity. Accuracy is converging around 90 percent across vendors.",
   "The durable advantages are ERP integrations and approval workflow adoption.",
   "Buyers in this segment usually evaluate three vendors and take four to six months to decide."]),
 "E02": ("expert", "Fractional CFO advising 15 mid-market companies", [
   "Most of my clients care about time to close more than invoice cost.",
   "Multi-entity support is the number one feature request I hear as companies grow past one subsidiary.",
   "Price sensitivity is high in distribution and retail, lower in software companies.",
   "I recommend Ledgerly to NetSuite shops and Billflow to Sage Intacct shops."]),
 "E03": ("expert", "Former VP Product at an AP automation company", [
   "Payments revenue, taking a fee on each vendor payment, is where the margins are in this category.",
   "Ledgerly only recently started offering payments, so they are behind on that revenue stream.",
   "Vendor portals create network effects if vendors log in regularly.",
   "Rate limits and API reliability matter more as customers automate close processes."]),
 "E04": ("expert", "Mid-market software investor (no position in Ledgerly)", [
   "Good companies in this category show net revenue retention above 110 percent.",
   "Gross churn under 10 percent a year is healthy for mid-market AP tools.",
   "The risk is that ERP bundling compresses prices for standalone vendors.",
   "Vertical needs like construction and nonprofits can be a wedge or a distraction."]),
 "E05": ("expert", "Implementation partner for NetSuite customers", [
   "We have implemented Ledgerly for about 30 NetSuite clients.",
   "Typical go-live is four to six weeks when vendor data is clean.",
   "Sage Intacct projects are harder; their connector is newer and less tested.",
   "Clients rarely leave once approvals run through Slack, because managers get used to it."]),
}


def stamp(i: int) -> str:
    s = 45 + i * 97
    return f"{s // 60:02d}:{s % 60:02d}"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for cid, (role, title, answers) in CALLS.items():
        turns = []
        for i, a in enumerate(answers):
            turns.append({"t": stamp(i), "speaker": "expert", "text": a})
        (OUT / f"{cid}.json").write_text(json.dumps({"id": cid, "role": role, "title": title, "company": "Ledgerly",
                                                     "date": "2026-11-0" + str(1 + len(cid) % 9), "turns": turns}, indent=1))
    print(f"wrote {len(CALLS)} calls")


if __name__ == "__main__":
    main()
