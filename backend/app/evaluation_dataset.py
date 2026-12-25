from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass

ENTITY_FIELDS = ("amount", "transactionId", "orderId", "account", "card")


@dataclass(frozen=True)
class GoldCase:
    case_id: str
    domain: str
    language: str
    channel: str
    message: str
    intent: str
    urgency: str
    route: str
    entities: dict[str, str | None]
    subject: str | None = None


def _scenario(
    *,
    key: str,
    domain: str,
    languages: tuple[str, str, str, str],
    channel: str,
    messages: tuple[str, str, str, str],
    intent: str,
    urgency: str,
    route: str,
    entities: dict[str, str | None],
    subject: str | None = None,
) -> list[GoldCase]:
    return [
        GoldCase(
            case_id=f"EVAL-{key}-{index + 1:02d}",
            domain=domain,
            language=languages[index],
            channel=channel,
            message=message,
            intent=intent,
            urgency=urgency,
            route=route,
            entities=dict.fromkeys(ENTITY_FIELDS) | entities,
            subject=subject,
        )
        for index, message in enumerate(messages)
    ]


_SCENARIOS: tuple[list[GoldCase], ...] = (
    _scenario(
        key="TRANSFER-01",
        domain="transfer_dispute",
        languages=("pidgin", "english", "mixed", "english"),
        channel="whatsapp",
        messages=(
            "Abeg check transfer TRX-110284. Una debit ₦45,000 since morning but receiver never see am.",
            "The ₦45,000 transfer with reference TRX-110284 has been pending since 8am and the beneficiary has not received it.",
            "Please this transfer no enter. Ref TRX-110284, amount na ₦45,000 and I was debited already.",
            "I sent ₦45,000 this morning under TRX-110284. My balance reduced, but the recipient still has nothing.",
        ),
        intent="Transfer pending",
        urgency="high",
        route="Transfers",
        entities={
            "amount": "₦45,000",
            "transactionId": "TRX-110284",
        },
    ),
    _scenario(
        key="TRANSFER-02",
        domain="transfer_dispute",
        languages=("english", "pidgin", "mixed", "english"),
        channel="email",
        subject="Payroll transfer has not arrived",
        messages=(
            "Our staff member has not received the NGN 280,000 payroll transfer sent yesterday. Reference TRX-772910. Payroll closes today.",
            "That ₦280,000 salary transfer from yesterday never enter. TRX-772910. Abeg treat am today.",
            "Payroll transfer TRX-772910 still dey pending. NGN 280,000 has left our account and this is affecting salary payment.",
            "Please urgently investigate TRX-772910. The NGN 280,000 payroll payment remains outstanding after one business day.",
        ),
        intent="Transfer pending",
        urgency="high",
        route="Transfers",
        entities={
            "amount": "NGN 280,000",
            "transactionId": "TRX-772910",
        },
    ),
    _scenario(
        key="TRANSFER-03",
        domain="transfer_dispute",
        languages=("pidgin", "english", "mixed", "english"),
        channel="whatsapp",
        messages=(
            "I transfer ₦3,500 five minutes ago, e never show. Ref TRX-330041. How long e dey take?",
            "Can you tell me how long transfer TRX-330041 for ₦3,500 normally takes? I sent it five minutes ago.",
            "TRX-330041 no show yet, na ₦3,500. I just want know the normal waiting time.",
            "A ₦3,500 transfer made five minutes ago is still processing under TRX-330041. Is that expected?",
        ),
        intent="Transfer pending",
        urgency="low",
        route="Transfers",
        entities={
            "amount": "₦3,500",
            "transactionId": "TRX-330041",
        },
    ),
    _scenario(
        key="PAYMENT-01",
        domain="billing_dispute",
        languages=("pidgin", "english", "mixed", "english"),
        channel="whatsapp",
        messages=(
            "Light payment fail but una collect ₦12,600. Reference PAY-508811. Wetin happen?",
            "My electricity payment failed, but ₦12,600 was deducted. The payment reference is PAY-508811.",
            "PAY-508811 failed for electricity but I still got debited ₦12,600. Abeg help.",
            "The utility transaction PAY-508811 did not complete even though my account was charged ₦12,600.",
        ),
        intent="Payment failed",
        urgency="medium",
        route="Billing",
        entities={
            "amount": "₦12,600",
            "transactionId": "PAY-508811",
        },
    ),
    _scenario(
        key="PAYMENT-02",
        domain="billing_dispute",
        languages=("english", "pidgin", "mixed", "english"),
        channel="email",
        subject="Failed supplier payment",
        messages=(
            "Our NGN 640,000 supplier payment failed after debit. Reference PAY-901122. Production is waiting for the materials.",
            "Una debit our business NGN 640,000 but supplier payment PAY-901122 fail. This thing don stop production.",
            "Supplier payment PAY-901122 failed and NGN 640,000 don comot. We need urgent review because production is blocked.",
            "Please prioritise PAY-901122. The NGN 640,000 payment failed after debit and has halted a business-critical order.",
        ),
        intent="Payment failed",
        urgency="critical",
        route="Billing",
        entities={
            "amount": "NGN 640,000",
            "transactionId": "PAY-901122",
        },
    ),
    _scenario(
        key="PAYMENT-03",
        domain="billing_dispute",
        languages=("pidgin", "english", "mixed", "english"),
        channel="whatsapp",
        messages=(
            "Data subscription no work. ₦2,000 leave my account, ref PAY-224477.",
            "The ₦2,000 data purchase under PAY-224477 failed, although I was charged.",
            "PAY-224477 no deliver data but ₦2,000 was deducted. Please check.",
            "I was debited ₦2,000 for PAY-224477, but the mobile data purchase was unsuccessful.",
        ),
        intent="Payment failed",
        urgency="medium",
        route="Billing",
        entities={
            "amount": "₦2,000",
            "transactionId": "PAY-224477",
        },
    ),
    _scenario(
        key="DUPLICATE-01",
        domain="duplicate_charge",
        languages=("english", "pidgin", "mixed", "english"),
        channel="email",
        subject="Charged twice at the same merchant",
        messages=(
            "My card ending 8821 was charged twice for NGN 24,500 at Shoprite. Please review the duplicate.",
            "Card wey end 8821 charge me two times for ₦24,500 at Shoprite. Na one purchase I make.",
            "I made one Shoprite purchase but card 8821 got two NGN 24,500 debits.",
            "There are two identical NGN 24,500 Shoprite entries on card ending 8821, but I authorised only one.",
        ),
        intent="Duplicate debit",
        urgency="high",
        route="Billing",
        entities={
            "amount": "NGN 24,500",
            "card": "•••• 8821",
        },
    ),
    _scenario(
        key="DUPLICATE-02",
        domain="duplicate_charge",
        languages=("pidgin", "english", "mixed", "english"),
        channel="whatsapp",
        messages=(
            "Subscription SUB-99012 debit ₦8,999 twice this morning. Abeg remove the extra one.",
            "I have two ₦8,999 renewal charges with the same reference SUB-99012.",
            "SUB-99012 show two times for ₦8,999 but na one subscription renewal.",
            "The same ₦8,999 subscription renewal appears twice under SUB-99012 today.",
        ),
        intent="Duplicate debit",
        urgency="medium",
        route="Billing",
        entities={
            "amount": "₦8,999",
            "transactionId": "SUB-99012",
        },
    ),
    _scenario(
        key="DUPLICATE-03",
        domain="duplicate_charge",
        languages=("english", "pidgin", "mixed", "english"),
        channel="email",
        subject="Duplicate fuel-station debit",
        messages=(
            "A NGN 17,300 fuel purchase appears twice on card ending 6140. Both entries posted today.",
            "Fuel station charge ₦17,300 enter two times for card 6140 today.",
            "Card ending 6140 get duplicate NGN 17,300 fuel debit. I only paid once.",
            "Please investigate two matching NGN 17,300 transactions on card 6140 for one fuel purchase.",
        ),
        intent="Duplicate debit",
        urgency="medium",
        route="Billing",
        entities={
            "amount": "NGN 17,300",
            "card": "•••• 6140",
        },
    ),
    _scenario(
        key="FRAUD-01",
        domain="fraud_unauthorised",
        languages=("english", "pidgin", "mixed", "english"),
        channel="whatsapp",
        messages=(
            "I DID NOT AUTHORISE this ₦155,000 debit. Card ends 4902. Block the card and get a human now.",
            "Na who use my card 4902 collect ₦155,000? No be me. Make una block am sharp sharp!",
            "This ₦155,000 debit on card ending 4902 is not mine o. I need fraud team immediately.",
            "An unauthorised ₦155,000 transaction has appeared on card 4902. I need urgent fraud assistance.",
        ),
        intent="Fraud report",
        urgency="critical",
        route="Fraud",
        entities={
            "amount": "₦155,000",
            "card": "•••• 4902",
        },
    ),
    _scenario(
        key="FRAUD-02",
        domain="fraud_unauthorised",
        languages=("pidgin", "english", "mixed", "english"),
        channel="email",
        subject="Unknown transfer from my account",
        messages=(
            "I no send TRX-661250 and I no know the receiver. ₦72,000 comot from account 0192844410.",
            "I do not recognise transfer TRX-661250 for NGN 72,000 from account 0192844410.",
            "Transfer TRX-661250 remove ₦72,000 from 0192844410 and na not me initiate am.",
            "Please treat TRX-661250 as unauthorised. I did not make the NGN 72,000 transfer from account 0192844410.",
        ),
        intent="Fraud report",
        urgency="critical",
        route="Fraud",
        entities={
            "amount": "₦72,000",
            "transactionId": "TRX-661250",
            "account": "••••••4410",
        },
    ),
    _scenario(
        key="FRAUD-03",
        domain="fraud_unauthorised",
        languages=("english", "pidgin", "mixed", "english"),
        channel="whatsapp",
        messages=(
            "There is a ₦6,450 online purchase on card ending 7708 that I did not make.",
            "Online payment ₦6,450 show for card 7708. No be me do am.",
            "I don't recognise this ₦6,450 web purchase on card 7708. Abeg help.",
            "Card 7708 has been used for an unknown online transaction of NGN 6,450.",
        ),
        intent="Fraud report",
        urgency="high",
        route="Fraud",
        entities={
            "amount": "₦6,450",
            "card": "•••• 7708",
        },
    ),
    _scenario(
        key="DELAY-01",
        domain="delivery_complaint",
        languages=("pidgin", "english", "mixed", "english"),
        channel="whatsapp",
        messages=(
            "Order ORD-18044 suppose reach yesterday but tracking never move for three days.",
            "ORD-18044 was due yesterday, and its tracking has not changed for three days.",
            "My order ORD-18044 no arrive. Delivery date pass yesterday and tracking is stuck.",
            "Please provide an update for ORD-18044. It is overdue and has shown no tracking movement for three days.",
        ),
        intent="Delivery delayed",
        urgency="medium",
        route="Logistics",
        entities={
            "orderId": "ORD-18044",
        },
    ),
    _scenario(
        key="DELAY-02",
        domain="delivery_complaint",
        languages=("english", "pidgin", "mixed", "english"),
        channel="email",
        subject="Medical supplies are overdue",
        messages=(
            "Order ORD-77102 contains clinic supplies and is four days overdue. We need it before tomorrow morning.",
            "Clinic order ORD-77102 don late four days. We need the supplies before tomorrow morning.",
            "ORD-77102 is four days late and na medical supplies we need urgently for tomorrow.",
            "Please urgently locate ORD-77102. The overdue package contains time-sensitive clinic supplies.",
        ),
        intent="Delivery delayed",
        urgency="high",
        route="Logistics",
        entities={
            "orderId": "ORD-77102",
        },
    ),
    _scenario(
        key="DELAY-03",
        domain="delivery_complaint",
        languages=("pidgin", "english", "mixed", "english"),
        channel="whatsapp",
        messages=(
            "ORD-33012 still show in transit since yesterday. When e go reach?",
            "Could you confirm the expected delivery time for ORD-33012? It has been in transit since yesterday.",
            "Order ORD-33012 dey in transit since yesterday. I just need new delivery estimate.",
            "Tracking for ORD-33012 has remained in transit for one day. Please advise on the estimated arrival.",
        ),
        intent="Delivery delayed",
        urgency="low",
        route="Logistics",
        entities={
            "orderId": "ORD-33012",
        },
    ),
    _scenario(
        key="MISSING-01",
        domain="delivery_complaint",
        languages=("english", "pidgin", "mixed", "english"),
        channel="email",
        subject="Marked delivered but not received",
        messages=(
            "Order ORD-55190 is marked delivered, but nobody at my address received it and the rider never called.",
            "App say ORD-55190 don deliver but I no see package and rider no call.",
            "ORD-55190 shows delivered but nothing reach my house. Nobody collect am.",
            "I am disputing the delivery of ORD-55190. The parcel is missing despite the delivered status.",
        ),
        intent="Delivery missing",
        urgency="high",
        route="Logistics",
        entities={
            "orderId": "ORD-55190",
        },
    ),
    _scenario(
        key="MISSING-02",
        domain="delivery_complaint",
        languages=("pidgin", "english", "mixed", "english"),
        channel="whatsapp",
        messages=(
            "Rider mark ORD-90914 delivered ten minutes ago but I dey house and nothing come.",
            "ORD-90914 was marked delivered ten minutes ago, although I am home and have not received it.",
            "Order ORD-90914 say delivered just now but package no dey here.",
            "The delivery status for ORD-90914 is incorrect. No parcel was handed to me.",
        ),
        intent="Delivery missing",
        urgency="high",
        route="Logistics",
        entities={
            "orderId": "ORD-90914",
        },
    ),
    _scenario(
        key="CHANGE-01",
        domain="delivery_complaint",
        languages=("english", "pidgin", "mixed", "english"),
        channel="email",
        subject="Change delivery destination",
        messages=(
            "Please redirect order ORD-40018 from Kaduna to Abuja because I will be away this week.",
            "Abeg change ORD-40018 delivery from Kaduna go Abuja. I no dey Kaduna this week.",
            "Can una send ORD-40018 to Abuja instead of Kaduna? I travelled.",
            "I would like to change the destination for ORD-40018 from Kaduna to Abuja if it has not dispatched.",
        ),
        intent="Delivery change",
        urgency="low",
        route="Logistics",
        entities={
            "orderId": "ORD-40018",
        },
    ),
    _scenario(
        key="CHANGE-02",
        domain="delivery_complaint",
        languages=("pidgin", "english", "mixed", "english"),
        channel="whatsapp",
        messages=(
            "I put wrong phone number for ORD-73014. Abeg change contact before rider carry am.",
            "The contact number on ORD-73014 is incorrect. Can it be changed before dispatch?",
            "Please update ORD-73014 phone number before e leave warehouse.",
            "I need to correct the delivery contact attached to ORD-73014 before it is sent out.",
        ),
        intent="Delivery change",
        urgency="medium",
        route="Logistics",
        entities={
            "orderId": "ORD-73014",
        },
    ),
    _scenario(
        key="ACCESS-01",
        domain="account_issue",
        languages=("pidgin", "english", "mixed", "english"),
        channel="whatsapp",
        messages=(
            "I change phone yesterday and since then I no fit login merchant account. My shop don stop.",
            "I cannot access our merchant account after changing phones yesterday, and the business is unable to operate.",
            "After device change I no fit enter merchant dashboard. This is blocking sales.",
            "The merchant dashboard has locked me out following a phone change, preventing us from processing orders.",
        ),
        intent="Account access",
        urgency="high",
        route="Account Support",
        entities={},
    ),
    _scenario(
        key="ACCESS-02",
        domain="account_issue",
        languages=("english", "pidgin", "mixed", "english"),
        channel="email",
        subject="Password reset link expired",
        messages=(
            "My password-reset link expired again. I need to download a statement today.",
            "Reset link don expire again. I need enter account download statement today.",
            "The password link expire again and I need account access before end of today.",
            "Please help with account access. The latest reset link is no longer valid and my statement is time-sensitive.",
        ),
        intent="Account access",
        urgency="medium",
        route="Account Support",
        entities={},
    ),
    _scenario(
        key="VERIFY-01",
        domain="account_issue",
        languages=("pidgin", "english", "mixed", "english"),
        channel="whatsapp",
        messages=(
            "How long account verification dey take? I submit documents on Friday.",
            "How long does account verification normally take? My documents were submitted on Friday.",
            "I submitted verification since Friday. Abeg when should I expect update?",
            "Please advise on the normal verification timeline for documents uploaded on Friday.",
        ),
        intent="Account verification",
        urgency="low",
        route="Compliance",
        entities={},
    ),
    _scenario(
        key="REFUND-01",
        domain="billing_dispute",
        languages=("english", "pidgin", "mixed", "english"),
        channel="email",
        subject="Refund has not reflected",
        messages=(
            "The merchant approved a NGN 32,000 refund five days ago, but it has not reflected. Reference REF-66109.",
            "Merchant say dem refund ₦32,000 five days ago but money never enter. REF-66109.",
            "Refund REF-66109 for NGN 32,000 never show after five days.",
            "Please review the outstanding NGN 32,000 refund under REF-66109, confirmed by the merchant five days ago.",
        ),
        intent="Refund pending",
        urgency="medium",
        route="Billing",
        entities={
            "amount": "NGN 32,000",
            "transactionId": "REF-66109",
        },
    ),
    _scenario(
        key="REFUND-02",
        domain="billing_dispute",
        languages=("pidgin", "english", "mixed", "english"),
        channel="whatsapp",
        messages=(
            "When ₦4,800 refund go enter? Shop confirm am yesterday. Ref REF-22017.",
            "When should the ₦4,800 refund under REF-22017 reflect? The merchant confirmed it yesterday.",
            "REF-22017 refund na ₦4,800 and merchant approve am yesterday. I just need timeline.",
            "Could you explain the expected timeline for the ₦4,800 merchant refund REF-22017?",
        ),
        intent="Refund pending",
        urgency="low",
        route="Billing",
        entities={
            "amount": "₦4,800",
            "transactionId": "REF-22017",
        },
    ),
    _scenario(
        key="FEE-01",
        domain="billing_dispute",
        languages=("english", "pidgin", "mixed", "english"),
        channel="email",
        subject="Unrecognised service fee",
        messages=(
            "Please explain the NGN 3,500 service fee on my July statement. This charge was not present last month.",
            "Wetin be this ₦3,500 service charge for July statement? I no see am last month.",
            "I need breakdown for NGN 3,500 July service fee because e no dey June statement.",
            "I am disputing a new NGN 3,500 service charge and need the applicable fee description.",
        ),
        intent="General enquiry",
        urgency="medium",
        route="Billing",
        entities={
            "amount": "NGN 3,500",
        },
    ),
)


GOLD_CASES: tuple[GoldCase, ...] = tuple(
    case for scenario in _SCENARIOS for case in scenario
)


def dataset_summary(cases: Iterable[GoldCase] = GOLD_CASES) -> dict:
    items = list(cases)
    return {
        "cases": len(items),
        "domains": sorted({item.domain for item in items}),
        "intents": sorted({item.intent for item in items}),
        "routes": sorted({item.route for item in items}),
        "channels": dict(sorted(Counter(item.channel for item in items).items())),
        "languages": dict(sorted(Counter(item.language for item in items).items())),
    }


assert len(GOLD_CASES) == 100
