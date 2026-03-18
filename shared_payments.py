"""
NexOra — Shared Payment & Subscription Gateway
================================================
Works for: HireOrbit · Campus360 · OmniDoctor
Razorpay integration: create order → verify → activate → feature-gate

Usage in any product's main.py:
    from shared_payments import payment_router, require_plan, PLANS
    app.include_router(payment_router, prefix="/api/payments", tags=["Billing"])
"""
import os, json, hmac, hashlib, secrets, logging
from datetime import datetime, timedelta
from typing import Optional, Dict
from fastapi import APIRouter, HTTPException, Header, Request, Depends
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()
log = logging.getLogger("payments")

RAZORPAY_KEY_ID     = os.getenv("RAZORPAY_KEY_ID", "")
RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET", "")
RAZORPAY_WEBHOOK_SECRET = os.getenv("RAZORPAY_WEBHOOK_SECRET", "")

# ── Subscription Plans (shared across all NexOra products) ──────────────────
PLANS: Dict[str, dict] = {
    "hireorbit": {
        "starter":    {"name": "Starter",    "price_inr": 4999,  "interviews_per_month": 20,  "agents_enabled": ["screening","resume","report","session","pipeline"], "color": "#0A84FF"},
        "growth":     {"name": "Growth",     "price_inr": 12999, "interviews_per_month": 100, "agents_enabled": ["screening","technical","resume","report","session","integrity","pipeline","voice"], "color": "#30D158"},
        "enterprise": {"name": "Enterprise", "price_inr": 29999, "interviews_per_month": -1,  "agents_enabled": ["screening","technical","managerial","behavioural","resume","report","session","integrity","pipeline","voice"], "color": "#FFD60A"},
    },
    "campus360": {
        "basic":      {"name": "Basic",      "price_inr": 2999,  "students": 200,  "agents_enabled": ["attendance_risk","ai_tutor","exam_evaluation","email_notification"], "color": "#2EC4B6"},
        "growth":     {"name": "Growth",     "price_inr": 8999,  "students": 1000, "agents_enabled": ["attendance_risk","ai_tutor","exam_evaluation","email_notification","mock_interview","placement_readiness","academic_performance","university_predictor","naac_report","scholarship_advisor"], "color": "#38bdf8"},
        "enterprise": {"name": "Enterprise", "price_inr": 19999, "students": -1,   "agents_enabled": ["ALL_18_AGENTS"], "color": "#a78bfa"},
    },
    "omnidoctor": {
        "clinic":     {"name": "Clinic",     "price_inr": 3999,  "patients_per_month": 500,  "agents_enabled": ["chat","scan_prescription","lab_report","medication_reminder","hospital_discovery"], "color": "#00B4A0"},
        "hospital":   {"name": "Hospital",   "price_inr": 9999,  "patients_per_month": 5000, "agents_enabled": ["chat","scan_prescription","lab_report","medication_reminder","hospital_discovery","insurance_policy","health_risk","emergency_response","family_health","cost_optimization","followup","chronic_disease"], "color": "#34d399"},
        "enterprise": {"name": "Enterprise", "price_inr": 24999, "patients_per_month": -1,   "agents_enabled": ["ALL_20_AGENTS"], "color": "#a78bfa"},
    },
}

# ── In-memory subscription store (replace with Supabase/PostgreSQL in prod) ──
_subscriptions: Dict[str, dict] = {}

def get_subscription(org_id: str) -> Optional[dict]:
    sub = _subscriptions.get(org_id)
    if sub and datetime.fromisoformat(sub["expires_at"]) > datetime.utcnow():
        return sub
    return None

def activate_subscription(org_id: str, product: str, plan: str, payment_id: str, years: int = 1) -> dict:
    plan_data = PLANS.get(product, {}).get(plan, {})
    sub = {
        "org_id": org_id, "product": product, "plan": plan,
        "plan_name": plan_data.get("name", plan),
        "payment_id": payment_id,
        "activated_at": datetime.utcnow().isoformat(),
        "expires_at": (datetime.utcnow() + timedelta(days=365 * years)).isoformat(),
        "status": "active",
        "agents_enabled": plan_data.get("agents_enabled", []),
        "limits": {k: v for k, v in plan_data.items() if k not in ("name","price_inr","agents_enabled","color")},
    }
    _subscriptions[org_id] = sub
    log.info(f"Subscription activated: {org_id} | {product} | {plan} | expires {sub['expires_at'][:10]}")
    return sub

# ── Feature Gate: call this in any agent route ───────────────────────────────
def require_plan(org_id: str, product: str, agent_name: str):
    """
    Raises 402 if org does not have an active subscription with access to this agent.
    Usage:  require_plan(org_id, "campus360", "naac_report")
    """
    sub = get_subscription(org_id)
    if not sub:
        raise HTTPException(402, detail=f"No active {product} subscription. Visit /billing to subscribe.")
    enabled = sub.get("agents_enabled", [])
    if "ALL_18_AGENTS" in enabled or "ALL_20_AGENTS" in enabled or "ALL_AGENTS" in enabled or agent_name in enabled:
        return sub
    raise HTTPException(403, detail=f"Agent '{agent_name}' not included in your '{sub['plan_name']}' plan. Upgrade to unlock.")

# ── Razorpay helpers ─────────────────────────────────────────────────────────
def _create_razorpay_order(amount_inr: int, receipt: str, notes: dict) -> dict:
    if not RAZORPAY_KEY_ID:
        return {"id": f"order_demo_{secrets.token_hex(8)}", "amount": amount_inr * 100, "currency": "INR", "demo": True}
    try:
        import razorpay
        client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))
        return client.order.create({"amount": amount_inr * 100, "currency": "INR", "receipt": receipt, "notes": notes})
    except Exception as e:
        log.error(f"Razorpay order error: {e}")
        raise HTTPException(500, "Payment gateway error. Try again.")

def _verify_signature(order_id: str, payment_id: str, signature: str) -> bool:
    msg = f"{order_id}|{payment_id}".encode()
    expected = hmac.new(RAZORPAY_KEY_SECRET.encode(), msg, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)

def _verify_webhook(payload: bytes, signature: str) -> bool:
    if not RAZORPAY_WEBHOOK_SECRET:
        return True  # Skip verification if secret not configured (dev mode)
    expected = hmac.new(RAZORPAY_WEBHOOK_SECRET.encode(), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)

# ── API Router ───────────────────────────────────────────────────────────────
payment_router = APIRouter()

class OrderReq(BaseModel):
    org_id: str; product: str; plan: str; years: int = 1
    contact_name: str = ""; contact_email: str = ""; contact_phone: str = ""

class VerifyReq(BaseModel):
    org_id: str; product: str; plan: str; years: int = 1
    razorpay_order_id: str; razorpay_payment_id: str; razorpay_signature: str

@payment_router.get("/plans/{product}")
async def get_plans(product: str):
    if product not in PLANS:
        raise HTTPException(404, f"Product '{product}' not found")
    return {"product": product, "plans": PLANS[product]}

@payment_router.post("/create-order")
async def create_order(req: OrderReq):
    plan_data = PLANS.get(req.product, {}).get(req.plan)
    if not plan_data:
        raise HTTPException(400, f"Invalid product/plan: {req.product}/{req.plan}")
    amount = plan_data["price_inr"] * req.years
    receipt = f"{req.product}_{req.org_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
    order = _create_razorpay_order(amount, receipt, {"org_id": req.org_id, "product": req.product, "plan": req.plan})
    return {
        "order_id": order["id"], "amount": order["amount"], "currency": "INR",
        "key_id": RAZORPAY_KEY_ID or "rzp_test_demo",
        "description": f"NexOra {req.product.title()} — {plan_data['name']} Plan × {req.years}yr",
        "prefill": {"name": req.contact_name, "email": req.contact_email, "contact": req.contact_phone},
        "demo_mode": order.get("demo", False),
    }

@payment_router.post("/verify")
async def verify_payment(req: VerifyReq):
    is_demo = req.razorpay_order_id.startswith("order_demo") or req.razorpay_payment_id.startswith("pay_demo")
    if not is_demo:
        if not RAZORPAY_KEY_SECRET:
            raise HTTPException(503, "Razorpay not configured. Add RAZORPAY_KEY_SECRET to .env")
        if not _verify_signature(req.razorpay_order_id, req.razorpay_payment_id, req.razorpay_signature):
            raise HTTPException(400, "Payment verification failed. Contact support.")
    sub = activate_subscription(req.org_id, req.product, req.plan, req.razorpay_payment_id, req.years)
    return {"status": "activated", "subscription": sub, "message": f"NexOra {req.product.title()} {sub['plan_name']} activated!"}

@payment_router.get("/status/{org_id}")
async def subscription_status(org_id: str, product: str = ""):
    sub = get_subscription(org_id)
    if not sub:
        return {"org_id": org_id, "status": "inactive", "message": "No active subscription"}
    return {"org_id": org_id, "status": "active", "subscription": sub}

@payment_router.post("/admin/toggle-agent")
async def admin_toggle_agent(org_id: str, agent_name: str, enabled: bool):
    """Super-admin: manually enable/disable a specific agent for an org."""
    sub = _subscriptions.get(org_id)
    if not sub:
        raise HTTPException(404, "Subscription not found")
    agents = sub.get("agents_enabled", [])
    if enabled and agent_name not in agents:
        agents.append(agent_name)
    elif not enabled and agent_name in agents:
        agents.remove(agent_name)
    sub["agents_enabled"] = agents
    return {"org_id": org_id, "agent": agent_name, "enabled": enabled, "current_agents": agents}

@payment_router.post("/webhook")
async def razorpay_webhook(request: Request, x_razorpay_signature: str = Header(None)):
    payload = await request.body()
    if x_razorpay_signature and RAZORPAY_WEBHOOK_SECRET:
        if not _verify_webhook(payload, x_razorpay_signature):
            raise HTTPException(400, "Invalid webhook signature")
    event = json.loads(payload)
    etype = event.get("event", "")
    if etype == "payment.captured":
        log.info(f"Webhook: payment captured {event['payload']['payment']['entity']['id']}")
    elif etype == "payment.failed":
        log.warning(f"Webhook: payment failed")
    return {"status": "ok"}

# ── Razorpay Checkout JS snippet (inject in any HTML) ────────────────────────
RAZORPAY_JS_SNIPPET = """
<script src="https://checkout.razorpay.com/v1/checkout.js"></script>
<script>
async function nexoraSubscribe(product, plan, orgId, contactName, contactEmail, contactPhone) {
  const orderRes = await fetch('/api/payments/create-order', {
    method: 'POST', headers: {'Content-Type':'application/json'},
    body: JSON.stringify({org_id:orgId, product, plan, years:1, contact_name:contactName, contact_email:contactEmail, contact_phone:contactPhone})
  });
  const order = await orderRes.json();
  if (order.demo_mode) {
    // Demo mode — simulate payment success
    await fetch('/api/payments/verify', {
      method: 'POST', headers: {'Content-Type':'application/json'},
      body: JSON.stringify({org_id:orgId, product, plan, years:1, razorpay_order_id:order.order_id, razorpay_payment_id:'pay_demo_'+Date.now(), razorpay_signature:'demo_sig'})
    });
    alert('✅ Demo subscription activated! Refresh to see unlocked features.');
    location.reload(); return;
  }
  const rzp = new Razorpay({
    key: order.key_id, amount: order.amount, currency: 'INR',
    name: 'NexOra AI', description: order.description, order_id: order.order_id,
    prefill: order.prefill, theme: {color: '#0A84FF'},
    handler: async function(response) {
      const verifyRes = await fetch('/api/payments/verify', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({org_id:orgId, product, plan, years:1, razorpay_order_id:response.razorpay_order_id, razorpay_payment_id:response.razorpay_payment_id, razorpay_signature:response.razorpay_signature})
      });
      const result = await verifyRes.json();
      if (result.status === 'activated') { alert('✅ ' + result.message); location.reload(); }
    }
  });
  rzp.open();
}
</script>
"""
