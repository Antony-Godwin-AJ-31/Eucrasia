"""
Comprehensive End-to-End Verification Suite for Eucrasia.
Verifies all 5 required portal linkages, Indian medicine catalog (>240k SKUs),
Emergency radar latency & accuracy, Wearable BLE/Bridge/Import APIs,
Hygiene checks, and Next.js frontend routes.
"""
from __future__ import annotations

import asyncio
import io
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import time
import uuid

import httpx

API_BASE = "http://127.0.0.1:8000/api/v1"
WEB_BASE = "http://127.0.0.1:3000"


def assert_true(cond: bool, msg: str):
    if not cond:
        raise AssertionError(msg)


def main() -> int:
    print("=== 1. Hygiene Gate Check ===")
    res = subprocess.run(
        [sys.executable, "scripts/check_hygiene.py"],
        capture_output=True,
        text=True,
        check=False,
    )
    print(res.stdout.strip())
    assert_true(res.returncode == 0, "Hygiene check failed!")

    with httpx.Client(timeout=30.0) as pub:
        print("\n=== 2. Health & Indian Medicine Catalog (246k+ SKUs) ===")
        h = pub.get(f"{API_BASE}/health")
        assert_true(h.status_code == 200, f"Health check failed: {h.status_code}")
        print("Health:", h.json())

        t0 = time.perf_counter()
        cat_page = pub.get(f"{API_BASE}/medicines?page=1&page_size=12")
        assert_true(cat_page.status_code == 200, f"GET /medicines failed: {cat_page.text}")
        cat_data = cat_page.json()
        assert_true(cat_data["total"] > 240000, f"Expected >240k medicines, got {cat_data['total']}")

        cats = pub.get(f"{API_BASE}/medicines/categories")
        assert_true(cats.status_code == 200, f"GET /medicines/categories failed: {cats.text}")
        cat_list = cats.json()
        assert_true(len(cat_list) >= 14, f"Expected >=14 categories, got {len(cat_list)}")

        t_s0 = time.perf_counter()
        dolo_res = pub.get(f"{API_BASE}/medicines/search?q=dolo")
        t_search_ms = (time.perf_counter() - t_s0) * 1000
        assert_true(dolo_res.status_code == 200 and len(dolo_res.json()) > 0, "Dolo search empty")

        morph_res = pub.get(f"{API_BASE}/medicines/search?q=morphine")
        assert_true(morph_res.status_code == 200 and any(m.get("is_heavy_medication") for m in morph_res.json()), "Morphine heavy flag missing")
        dolo_otc = pub.get(f"{API_BASE}/medicines?q=dolo&prescription_type=otc&page_size=5")
        assert_true(dolo_otc.status_code == 200 and len(dolo_otc.json()["items"]) > 0, "Dolo OTC item missing")
        otc_item = dolo_otc.json()["items"][0]
        dolo_item = dolo_res.json()[0]
        print(f"Catalog OK: {cat_data['total']:,} total SKUs, {len(cat_list)} categories, FTS5 search in {t_search_ms:.1f}ms")

        print("\n=== 3. Emergency Radar & Multi-Source Local Discovery (Hospitals, Clinics, Pharmacies) ===")
        for city, lat, lng in [("Chennai", 13.0827, 80.2707), ("Bengaluru", 12.9716, 77.5946)]:
            t_e0 = time.perf_counter()
            eh = pub.get(f"{API_BASE}/discovery/hospitals?lat={lat}&lng={lng}&radius_km=10")
            ea = pub.get(f"{API_BASE}/discovery/ambulances?lat={lat}&lng={lng}")
            ep = pub.get(f"{API_BASE}/discovery/pharmacies?lat={lat}&lng={lng}&radius_km=10")
            ec = pub.get(f"{API_BASE}/discovery/clinics?lat={lat}&lng={lng}&radius_km=10")
            elapsed_ms = (time.perf_counter() - t_e0) * 1000
            assert_true(eh.status_code == 200 and len(eh.json()) >= 15, f"{city} hospitals/clinics too few: {len(eh.json()) if eh.status_code == 200 else eh.text}")
            assert_true(ea.status_code == 200 and len(ea.json()) >= 1, f"{city} ambulances failed")
            assert_true(ep.status_code == 200 and len(ep.json()) >= 15, f"{city} pharmacies too few: {len(ep.json()) if ep.status_code == 200 else ep.text}")
            assert_true(ec.status_code == 200 and len(ec.json()) >= 10, f"{city} clinics/doctors too few: {len(ec.json()) if ec.status_code == 200 else ec.text}")
            assert_true(elapsed_ms < 8000, f"{city} discovery too slow: {elapsed_ms:.0f}ms")
            amb_phones = " ".join(str(a.get("contact_number") or a.get("phone") or "") for a in ea.json())
            assert_true("108" in amb_phones or "112" in amb_phones, f"India 108/112 missing in {city}")
            print(f"{city}: {len(eh.json())} facilities, {len(ec.json())} clinics/doctors, {len(ep.json())} pharmacies, {len(ea.json())} EMS in {elapsed_ms:.0f}ms")

        cbe_p = pub.get(f"{API_BASE}/discovery/pharmacies?lat=11.0168&lng=76.9558&radius_km=10")
        assert_true(cbe_p.status_code == 200 and len(cbe_p.json()) >= 15, f"Coimbatore pharmacies too few: {len(cbe_p.json()) if cbe_p.status_code == 200 else cbe_p.text}")
        print(f"Coimbatore: {len(cbe_p.json())} pharmacies discovered (nearest {cbe_p.json()[0]['name']} at {cbe_p.json()[0]['distance_km']:.1f}km)")

    print("\n=== 4. Wearables: Device Register + Bridge X-Device-Token + Health Export Import ===")
    with httpx.Client(timeout=30.0) as patient:
        s_init = patient.post(f"{API_BASE}/session/init")
        assert_true(s_init.status_code == 200, f"Session init failed: {s_init.text}")
        patient_session_id = s_init.json()["session_id"]

        dev_res = patient.post(
            f"{API_BASE}/rhm/devices",
            json={
                "device_name": "E2E Polar H10",
                "device_type": "SMARTWATCH",
                "device_category": "WEARABLE",
                "manufacturer": "Polar",
                "integration_type": "BLUETOOTH_BLE",
            },
        )
        assert_true(dev_res.status_code in (200, 201), f"Device register failed: {dev_res.text}")
        device_id = dev_res.json()["id"]

        tok_res = patient.post(f"{API_BASE}/rhm/devices/{device_id}/ingest-token")
        assert_true(tok_res.status_code == 200, f"Ingest token failed: {tok_res.text}")
        ingest_token = tok_res.json()["ingest_token"]

        bridge_res = patient.post(
            f"{API_BASE}/rhm/ingest/bridge",
            headers={"X-Device-Token": ingest_token},
            json={
                "readings": [
                    {
                        "source": "iOS Shortcut Bridge",
                        "vital_type": "HEART_RATE",
                        "value": 78,
                        "unit": "bpm",
                        "measurement_quality": "VALID",
                        "measured_at": "2026-12-02T18:00:00Z",
                    }
                ],
                "location": {"latitude": 13.0827, "longitude": 80.2707, "accuracy": 12},
            },
        )
        assert_true(
            bridge_res.status_code in (200, 201) and bridge_res.json().get("ingested_count") == 1,
            f"Bridge ingest failed: {bridge_res.status_code} {bridge_res.text}",
        )

        csv_content = "timestamp,heart_rate,spo2,steps\n2026-12-01T10:00:00Z,74,99,1200\n"
        imp_res = patient.post(
            f"{API_BASE}/rhm/import",
            files={"file": ("health_export.csv", io.BytesIO(csv_content.encode()), "text/csv")},
        )
        assert_true(imp_res.status_code == 200, f"CSV import failed: {imp_res.text}")
        print(f"Wearables OK: session={patient_session_id[:8]}, device={device_id[:8]}, bridge+import verified")

        print("\n=== 5. Linkage 1 (Optional Assessment -> Practitioner) & Linkage 2 (Optional Rx) ===")
        # Case A: Opt-out (share_with_practitioner = False)
        c1 = patient.post(f"{API_BASE}/consultations/").json()["id"]
        patient.post(f"{API_BASE}/consultations/{c1}/intake", json={"responses": {"reason": "Private mild headache"}})
        pref1 = patient.patch(f"{API_BASE}/consultations/{c1}/review-preference", json={"share_with_practitioner": False})
        assert_true(pref1.status_code == 200 and pref1.json()["share_with_practitioner"] is False, "Opt-out failed")

        # Case B: Opt-in (share_with_practitioner = True)
        c2 = patient.post(f"{API_BASE}/consultations/").json()["id"]
        patient.post(f"{API_BASE}/consultations/{c2}/intake", json={"responses": {"reason": "E2E Fever 101F & cough"}})
        pref2 = patient.patch(f"{API_BASE}/consultations/{c2}/review-preference", json={"share_with_practitioner": True})
        assert_true(pref2.status_code == 200 and pref2.json()["share_with_practitioner"] is True, "Opt-in failed")

        with httpx.Client(timeout=30.0) as prac:
            g = prac.post(
                f"{API_BASE}/auth/google-login",
                json={"credential": "mock_google_token_for_e2edoc@eucrasia.org", "role": "practitioner"},
            )
            assert_true(g.status_code == 200, f"Prac dev login failed: {g.text}")
            prac_headers = {"Authorization": f"Bearer {g.json()['access_token']}"}

            queue = prac.get(f"{API_BASE}/cases/", headers=prac_headers)
            assert_true(queue.status_code == 200, f"GET /cases failed: {queue.text}")
            case_ids = {item["id"] for item in queue.json()}
            assert_true(c1 not in case_ids, "Opted-out consultation c1 leaked to practitioner queue!")
            assert_true(c2 in case_ids, "Opted-in consultation c2 missing from practitioner queue!")

            claim = prac.post(f"{API_BASE}/cases/{c2}/claim", headers=prac_headers)
            assert_true(claim.status_code == 200, f"Claim case failed: {claim.text}")

            assess = prac.post(
                f"{API_BASE}/cases/{c2}/assessment",
                headers=prac_headers,
                json={
                    "diagnostic_impression": "Acute viral febrile illness",
                    "treatment_plan": "Antipyretics and hydration",
                    "patient_instructions": "Take rest and monitor temperature",
                    "ai_alignment": "accepted",
                },
            )
            assert_true(assess.status_code == 200, f"Save assessment failed: {assess.text}")

            rx_res = prac.post(
                f"{API_BASE}/cases/{c2}/prescriptions",
                headers=prac_headers,
                json={
                    "items": [
                        {
                            "medicine_id": dolo_item["id"],
                            "medication_name": dolo_item["brand_name"],
                            "dosage": dolo_item["strength"] or "650 mg",
                            "frequency": "Twice daily",
                            "duration_days": 3,
                            "quantity": 6,
                        }
                    ],
                    "notes": "After meals",
                    "validity_days": 14,
                },
            )
            assert_true(rx_res.status_code == 201, f"Create prescription failed: {rx_res.text}")
            rx_id = rx_res.json()["id"]

            # Verify Case can also complete WITHOUT needing Rx required (test another opt-in case c3)
            c3 = patient.post(f"{API_BASE}/consultations/").json()["id"]
            patient.post(f"{API_BASE}/consultations/{c3}/intake", json={"responses": {"reason": "Dietary guidance check"}})
            patient.patch(f"{API_BASE}/consultations/{c3}/review-preference", json={"share_with_practitioner": True})
            assert_true(prac.post(f"{API_BASE}/cases/{c3}/claim", headers=prac_headers).status_code == 200, "c3 claim failed")
            assert_true(
                prac.post(
                    f"{API_BASE}/cases/{c3}/assessment",
                    headers=prac_headers,
                    json={
                        "diagnostic_impression": "Dietary counseling only",
                        "treatment_plan": "Hydration & balanced diet",
                        "patient_instructions": "No medication needed",
                        "ai_alignment": "accepted",
                    },
                ).status_code == 200,
                "c3 assessment failed",
            )
            comp = prac.post(f"{API_BASE}/cases/{c3}/complete", headers=prac_headers, json={"final_notes": "No Rx required"})
            assert_true(comp.status_code == 200, f"Complete without Rx failed: {comp.text}")

        my_rx = patient.get(f"{API_BASE}/pharmacy/prescriptions/my")
        assert_true(my_rx.status_code == 200 and any(r["id"] == rx_id for r in my_rx.json()), "Patient cannot see issued Rx")
        print(f"Linkage 1 & 2 OK: private case hidden, shared case claimed & assessed, optional Rx {rx_id[:8]} + non-Rx completion verified")

        print("\n=== 6. Linkage 3 (Mandatory Health Monitor <-> Caregiver) & Linkage 4 (Optional Caregiver -> Emergency) ===")
        pin_res = patient.post(f"{API_BASE}/practitioners/patients/pairing-pin/generate")
        assert_true(pin_res.status_code == 200, f"Generate PIN failed: {pin_res.text}")
        pin = pin_res.json()["pin"]

        with httpx.Client(timeout=30.0) as cg:
            cg_login = cg.post(
                f"{API_BASE}/auth/google-login",
                json={"credential": "mock_google_token_for_e2ecg@eucrasia.org", "role": "caregiver"},
            )
            assert_true(cg_login.status_code == 200, f"Caregiver login failed: {cg_login.text}")
            cg_headers = {"Authorization": f"Bearer {cg_login.json()['access_token']}"}

            claim_pin = cg.post(f"{API_BASE}/practitioners/patients/pairing-pin/claim", headers=cg_headers, json={"pin": pin})
            assert_true(claim_pin.status_code == 200, f"Claim PIN failed: {claim_pin.text}")

            linked = cg.get(f"{API_BASE}/practitioners/patients/caregiver/patients", headers=cg_headers)
            assert_true(linked.status_code == 200 and any(p["patient_id"] == patient_session_id for p in linked.json()["patients"]), "Caregiver patient list missing paired patient")

            cg_dash = cg.get(f"{API_BASE}/practitioners/patients/{patient_session_id}/rhm", headers=cg_headers)
            assert_true(cg_dash.status_code == 200, f"Caregiver RHM view failed: {cg_dash.text}")

            sos_res = patient.post(f"{API_BASE}/rhm/engine/sos", json={"latitude": 13.0827, "longitude": 80.2707, "note": "E2E SOS check"})
            assert_true(sos_res.status_code == 201, f"Patient SOS failed: {sos_res.text}")
            sos_event_id = sos_res.json()["id"]

            ack_res = cg.post(
                f"{API_BASE}/practitioners/patients/{patient_session_id}/rhm/events/{sos_event_id}/acknowledge",
                headers=cg_headers,
            )
            assert_true(ack_res.status_code == 200 and ack_res.json()["status"] == "acknowledged", f"Caregiver ACK failed: {ack_res.text}")

            tog_res = cg.patch(
                f"{API_BASE}/practitioners/patients/{patient_session_id}/emergency-setting",
                headers=cg_headers,
                json={"caregiver_emergency_enabled": True},
            )
            assert_true(tog_res.status_code == 200 and tog_res.json()["caregiver_emergency_enabled"] is True, "Toggle emergency failed")

            trig_res = cg.post(
                f"{API_BASE}/practitioners/patients/{patient_session_id}/trigger-emergency",
                headers=cg_headers,
            )
            assert_true(trig_res.status_code == 200 and trig_res.json()["emergency_numbers"]["ambulance"] == "108", f"Caregiver emergency trigger failed: {trig_res.text}")
            print(f"Linkage 3 & 4 OK: paired via code {pin}, vitals viewed, SOS acknowledged, optional Emergency escalation triggered")

        print("\n=== 7. Linkage 5 (Mandatory Medicine Delivery -> Delivery Partner) ===")
        # Reset any leftover active E2E test partners from prior runs so fresh courier gets dispatched
        db_path = Path(__file__).resolve().parent.parent / "backend" / "local.db"
        if db_path.exists():
            with sqlite3.connect(str(db_path)) as con:
                con.execute("UPDATE delivery_partners SET status = 'OFFLINE' WHERE full_name = 'E2E Delivery Partner'")
                con.commit()
        with httpx.Client(timeout=30.0) as dp:
            phone = f"+91-9{str(uuid.uuid4().int)[:9]}"
            dp_reg = dp.post(
                f"{API_BASE}/delivery-partners/register",
                json={"full_name": "E2E Delivery Partner", "phone": phone, "password": "partner_pass_123"},
            )
            assert_true(dp_reg.status_code == 200, f"DP register failed: {dp_reg.text}")
            dp_id = dp_reg.json()["id"]
            dp_headers = {"Authorization": f"Bearer {dp_reg.json()['access_token']}"}

            st_res = dp.patch(
                f"{API_BASE}/delivery-partners/{dp_id}/status",
                headers=dp_headers,
                json={"status": "active", "current_lat": 13.0827, "current_lng": 80.2707},
            )
            assert_true(st_res.status_code == 200, f"DP go online failed: {st_res.text}")

            # Ensure at least one OTC direct order is placed and assigned
            otc_res = patient.post(
                f"{API_BASE}/pharmacy/direct-orders",
                json={
                    "delivery_address": "12 Anna Salai, Chennai 600002",
                    "items": [{"medicine_id": otc_item["id"], "medication_name": otc_item["brand_name"], "dosage": otc_item["strength"] or "Standard", "quantity": 1}],
                },
            )
            assert_true(otc_res.status_code == 200, f"Direct OTC order failed: {otc_res.text}")
            otc_order_id = otc_res.json()["id"]

            # Also place Rx order from Linkage 2
            rx_order_res = patient.post(
                f"{API_BASE}/pharmacy/orders",
                json={
                    "prescription_id": rx_id,
                    "consultation_id": c2,
                    "delivery_address": "12 Anna Salai, Chennai 600002",
                    "items": [{"medicine_id": dolo_item["id"], "medication_name": dolo_item["brand_name"], "dosage": "650 mg", "quantity": 6}],
                },
            )
            assert_true(rx_order_res.status_code == 200, f"Rx order failed: {rx_order_res.text}")
            rx_order_id = rx_order_res.json()["id"]

            # Wait for background assignment (~2s)
            assigned = False
            for _ in range(8):
                time.sleep(1.0)
                o_chk = patient.get(f"{API_BASE}/pharmacy/orders/{otc_order_id}").json()
                if o_chk.get("delivery_partner_name") or o_chk.get("status") == "delivery_assigned":
                    assigned = True
                    break
            assert_true(assigned, f"OTC order {otc_order_id} was not assigned to an active delivery partner!")

            asg = dp.get(f"{API_BASE}/delivery-partners/{dp_id}/assignments", headers=dp_headers)
            assert_true(asg.status_code == 200 and len(asg.json()) >= 1, f"Partner assignments empty: {asg.text}")

            # Pick an order assigned specifically to this partner (in case multiple online partners exist, fetch assigned DP from DB for OTP completion)
            first_order_id = asg.json()[0]["order_id"]
            acc = dp.patch(f"{API_BASE}/delivery-partners/{dp_id}/assignments/{first_order_id}", headers=dp_headers, json={"action": "accept"})
            assert_true(acc.status_code == 200, f"Accept assignment failed: {acc.text}")

            det = dp.get(f"{API_BASE}/delivery-partners/{dp_id}/orders/{first_order_id}", headers=dp_headers)
            assert_true(det.status_code == 200 and len(det.json().get("items", [])) >= 1, f"Partner order detail/items failed: {det.text}")

            # Verify location ping, available pool, full pickup + doorstep OTP lifecycle, and partner history
            loc_res = dp.patch(
                f"{API_BASE}/delivery-partners/{dp_id}/location",
                headers=dp_headers,
                json={"lat": 13.0835, "lng": 80.2715, "order_id": first_order_id},
            )
            assert_true(loc_res.status_code == 200, f"Partner location update failed: {loc_res.text}")

            pool_res = dp.get(f"{API_BASE}/delivery-partners/{dp_id}/available-orders", headers=dp_headers)
            assert_true(pool_res.status_code == 200, f"Available orders check failed: {pool_res.text}")

            for step_st in ("arrived_at_pharmacy", "pickup_verification"):
                st_u = dp.patch(f"{API_BASE}/pharmacy/orders/{first_order_id}/status", headers=dp_headers, json={"status": step_st})
                assert_true(st_u.status_code == 200, f"Status -> {step_st} failed: {st_u.text}")

            pk_otp_req = dp.post(f"{API_BASE}/pharmacy/orders/{first_order_id}/request-pickup-otp", headers=dp_headers)
            assert_true(pk_otp_req.status_code == 200 and pk_otp_req.json().get("pickup_otp_hint"), f"Request pickup OTP failed: {pk_otp_req.text}")
            pk_otp = pk_otp_req.json()["pickup_otp_hint"]

            ver_pk = dp.post(f"{API_BASE}/pharmacy/orders/{first_order_id}/verify-pickup", headers=dp_headers, json={"otp": pk_otp})
            assert_true(ver_pk.status_code == 200 and ver_pk.json()["status"] == "medicine_collected", f"Verify pickup failed: {ver_pk.text}")

            for step_st in ("partner_en_route_to_patient", "arrived_at_patient"):
                st_u = dp.patch(f"{API_BASE}/pharmacy/orders/{first_order_id}/status", headers=dp_headers, json={"status": step_st})
                assert_true(st_u.status_code == 200, f"Status -> {step_st} failed: {st_u.text}")

            arr_res = dp.post(f"{API_BASE}/delivery-partners/{dp_id}/orders/{first_order_id}/notify-arrival", headers=dp_headers)
            assert_true(arr_res.status_code == 200, f"Notify patient arrival failed: {arr_res.text}")

            st_u = dp.patch(f"{API_BASE}/pharmacy/orders/{first_order_id}/status", headers=dp_headers, json={"status": "delivery_verification"})
            assert_true(st_u.status_code == 200, f"Status -> delivery_verification failed: {st_u.text}")

            otp_gen = patient.post(f"{API_BASE}/pharmacy/orders/{first_order_id}/generate-delivery-otp")
            assert_true(otp_gen.status_code == 200, f"Generate delivery OTP failed: {otp_gen.text}")
            plain_otp = otp_gen.json()["otp"]

            ver_del = dp.post(f"{API_BASE}/pharmacy/orders/{first_order_id}/verify-delivery", headers=dp_headers, json={"otp": plain_otp})
            assert_true(ver_del.status_code == 200 and ver_del.json()["status"] == "delivered", f"Verify delivery failed: {ver_del.text}")

            hist = dp.get(f"{API_BASE}/delivery-partners/{dp_id}/history", headers=dp_headers)
            assert_true(hist.status_code == 200 and hist.json().get("completed_count", 0) >= 1, f"Partner history failed: {hist.text}")

            dp.patch(f"{API_BASE}/delivery-partners/{dp_id}/status", headers=dp_headers, json={"status": "offline"})
            print(f"Linkage 5 OK: OTC {otc_order_id[:8]} + Rx {rx_order_id[:8]} placed; partner completed full pickup+dropoff OTP lifecycle ({first_order_id[:8]}, earnings Rs.{hist.json()['estimated_earnings_inr']})")

    print("\n=== 8. Frontend Route HTTP 200 Sweep ===")
    routes = [
        "/en",
        "/ta",
        "/en/assessment",
        "/en/assessment/flow",
        "/en/rhm",
        "/en/rhm/devices",
        "/en/rhm/devices/add",
        "/en/rhm/caregiver",
        "/en/emergency",
        "/en/pharmacy",
        "/en/pharmacy/direct-order",
        "/en/pharmacy/orders",
        "/en/prescriptions",
        "/en/practitioner/login",
        "/en/delivery-partner",
    ]
    with httpx.Client(timeout=15.0, follow_redirects=True) as web:
        for route in routes:
            r = web.get(f"{WEB_BASE}{route}")
            assert_true(r.status_code == 200, f"Route {route} returned HTTP {r.status_code}")
    print(f"All {len(routes)} frontend routes returned HTTP 200.")
    print("\nALL END-TO-END CHECKS PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
