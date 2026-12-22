import asyncio
import time
import httpx
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from app.database import engine, AsyncSessionLocal
from app.main import app

async def init_db_migration():
    print("[MIGRATION] Ensuring database columns exist...")
    async with engine.begin() as conn:
        if "sqlite" in str(engine.url):
            # Check users columns
            res = await conn.execute(text("PRAGMA table_info(users)"))
            cols = [row[1] for row in res.fetchall()]
            if "role" not in cols:
                await conn.execute(text("ALTER TABLE users ADD COLUMN role VARCHAR(20) DEFAULT 'student' NOT NULL"))
                print("  + Added 'role' column to users table")

            # Check internships columns
            res_i = await conn.execute(text("PRAGMA table_info(internships)"))
            cols_i = [row[1] for row in res_i.fetchall()]
            if "employer_id" not in cols_i:
                await conn.execute(text("ALTER TABLE internships ADD COLUMN employer_id CHAR(36) REFERENCES users(id)"))
                print("  + Added 'employer_id' column to internships table")
            if "embedding" not in cols_i:
                await conn.execute(text("ALTER TABLE internships ADD COLUMN embedding JSON"))
                print("  + Added 'embedding' column to internships table")

            # Check resumes columns
            res_r = await conn.execute(text("PRAGMA table_info(resumes)"))
            cols_r = [row[1] for row in res_r.fetchall()]
            if "embedding" not in cols_r:
                await conn.execute(text("ALTER TABLE resumes ADD COLUMN embedding JSON"))
                print("  + Added 'embedding' column to resumes table")

            # Check student_profiles columns
            res_p = await conn.execute(text("PRAGMA table_info(student_profiles)"))
            cols_p = [row[1] for row in res_p.fetchall()]
            for c_name, c_type in [
                ("location", "VARCHAR(255)"),
                ("education", "JSON"),
                ("experience", "JSON"),
                ("certificates", "JSON"),
                ("skills", "JSON"),
                ("is_onboarding_completed", "BOOLEAN DEFAULT 0 NOT NULL"),
            ]:
                if c_name not in cols_p:
                    await conn.execute(text(f"ALTER TABLE student_profiles ADD COLUMN {c_name} {c_type}"))
                    print(f"  + Added '{c_name}' column to student_profiles table")


async def run_employer_tests():
    await init_db_migration()

    print("\n==================================================")
    print("STARTING EMPLOYER PORTAL VALIDATION TESTS")
    print("==================================================")

    ts = int(time.time())
    emp_a_email = f"employer_a_{ts}@company.com"
    emp_b_email = f"employer_b_{ts}@company.com"
    student_email = f"student_{ts}@university.edu"

    transport = ASGITransport(app=app)
    base_url = "http://test/api/v1"

    async with AsyncClient(transport=transport, base_url=base_url) as client:
        # 1. Register Employer A
        print("\n[TEST 1] Register Employer A...")
        reg_a = await client.post(
            "/auth/register",
            json={
                "full_name": "Employer Alice",
                "email": emp_a_email,
                "password": "Password123!",
                "role": "employer",
            },
        )
        assert reg_a.status_code == 201, f"Employer A reg failed: {reg_a.text}"
        a_data = reg_a.json()
        assert a_data["role"] == "employer"
        assert a_data["is_employer"] is True
        print(f"  Passed! Employer A registered with role={a_data['role']}")

        # Login Employer A
        login_a = await client.post(
            "/auth/login",
            json={"email": emp_a_email, "password": "Password123!"},
        )
        assert login_a.status_code == 200
        token_a = login_a.json()["access_token"]
        headers_a = {"Authorization": f"Bearer {token_a}"}

        # 2. Register Employer B
        print("\n[TEST 2] Register Employer B...")
        reg_b = await client.post(
            "/auth/register",
            json={
                "full_name": "Employer Bob",
                "email": emp_b_email,
                "password": "Password123!",
                "role": "employer",
            },
        )
        assert reg_b.status_code == 201
        login_b = await client.post(
            "/auth/login",
            json={"email": emp_b_email, "password": "Password123!"},
        )
        token_b = login_b.json()["access_token"]
        headers_b = {"Authorization": f"Bearer {token_b}"}
        print("  Passed! Employer B registered & logged in.")

        # 3. Check Employer A Stats (Empty)
        print("\n[TEST 3] Get Employer A stats...")
        stats_a = await client.get("/employer/stats", headers=headers_a)
        assert stats_a.status_code == 200
        print(f"  Stats: {stats_a.json()}")

        # 4. Employer A posts an internship
        print("\n[TEST 4] Employer A posts an internship...")
        post_res = await client.post(
            "/employer/internships",
            headers=headers_a,
            json={
                "title": "Backend Engineering Intern",
                "company": "Tech Corp",
                "description": "Build high performance FastAPI microservices and AI pipelines.",
                "location": "Bengaluru",
                "is_remote": True,
                "duration_weeks": 12,
                "stipend_amount": 25000,
                "sector": "Technology",
                "min_gpa": 7.5,
                "total_seats": 5,
            },
        )
        assert post_res.status_code == 201, f"Post failed: {post_res.text}"
        internship_a = post_res.json()
        internship_a_id = internship_a["id"]
        print(f"  Passed! Posted Internship ID: {internship_a_id}")

        # 5. Employer A views own internships
        print("\n[TEST 5] Employer A views own internships...")
        my_list = await client.get("/employer/internships", headers=headers_a)
        assert my_list.status_code == 200
        items = my_list.json()["items"]
        assert len(items) >= 1
        assert items[0]["id"] == internship_a_id
        print(f"  Passed! Found {len(items)} internship for Employer A.")

        # 6. Employer A edits own internship
        print("\n[TEST 6] Employer A edits own internship...")
        edit_res = await client.patch(
            f"/employer/internships/{internship_a_id}",
            headers=headers_a,
            json={"title": "Senior Backend Engineering Intern", "stipend_amount": 30000},
        )
        assert edit_res.status_code == 200
        assert edit_res.json()["title"] == "Senior Backend Engineering Intern"
        print("  Passed! Internship title updated.")

        # 7. Student registers and applies to Employer A's internship
        print("\n[TEST 7] Student registers and applies...")
        reg_s = await client.post(
            "/auth/register",
            json={
                "full_name": "Charlie Student",
                "email": student_email,
                "password": "Password123!",
                "role": "student",
            },
        )
        assert reg_s.status_code == 201
        login_s = await client.post(
            "/auth/login",
            json={"email": student_email, "password": "Password123!"},
        )
        token_s = login_s.json()["access_token"]
        headers_s = {"Authorization": f"Bearer {token_s}"}

        # Apply to internship_a
        app_res = await client.post(
            "/applications/",
            headers=headers_s,
            json={
                "internship_id": internship_a_id,
                "cover_letter": "I love Python and FastAPI!",
            },
        )
        assert app_res.status_code == 201, f"Application failed: {app_res.text}"
        application_id = app_res.json()["id"]
        print(f"  Passed! Application created with ID: {application_id}")

        # 8. Employer A sees applicant
        print("\n[TEST 8] Employer A fetches applicants...")
        apps_res = await client.get(
            f"/employer/internships/{internship_a_id}/applicants",
            headers=headers_a,
        )
        assert apps_res.status_code == 200
        applicants = apps_res.json()["items"]
        assert len(applicants) == 1
        assert applicants[0]["applicant_name"] == "Charlie Student"
        assert applicants[0]["status"] == "applied"
        print("  Passed! Employer A sees Charlie Student in applicants list.")

        # 9. Employer A shortlists candidate
        print("\n[TEST 9] Employer A shortlists candidate...")
        shortlist_res = await client.patch(
            f"/employer/applications/{application_id}/status",
            headers=headers_a,
            json={"status": "shortlisted"},
        )
        assert shortlist_res.status_code == 200
        assert shortlist_res.json()["status"] == "shortlisted"
        print("  Passed! Application status changed to 'shortlisted'.")

        # 10. Employer A rejects candidate
        print("\n[TEST 10] Employer A rejects candidate...")
        reject_res = await client.patch(
            f"/employer/applications/{application_id}/status",
            headers=headers_a,
            json={"status": "rejected"},
        )
        assert reject_res.status_code == 200
        assert reject_res.json()["status"] == "rejected"
        print("  Passed! Application status changed to 'rejected'.")

        # 11. SECURITY TEST: Employer B attempts to access Employer A's internship
        print("\n[TEST 11] SECURITY: Employer B tries to view Employer A's internship...")
        sec_get = await client.get(
            f"/employer/internships/{internship_a_id}",
            headers=headers_b,
        )
        assert sec_get.status_code in (403, 404), f"Expected 403/404, got {sec_get.status_code}"
        print("  Passed! Employer B forbidden from accessing Employer A's internship.")

        # 12. SECURITY TEST: Employer B attempts to view Employer A's applicants
        print("\n[TEST 12] SECURITY: Employer B tries to view Employer A's applicants...")
        sec_apps = await client.get(
            f"/employer/internships/{internship_a_id}/applicants",
            headers=headers_b,
        )
        assert sec_apps.status_code in (403, 404)
        print("  Passed! Employer B forbidden from accessing Employer A's applicants.")

        # 13. SECURITY TEST: Employer B attempts to update Employer A's applicant status
        print("\n[TEST 13] SECURITY: Employer B tries to update Employer A's applicant status...")
        sec_update = await client.patch(
            f"/employer/applications/{application_id}/status",
            headers=headers_b,
            json={"status": "shortlisted"},
        )
        assert sec_update.status_code in (403, 404)
        print("  Passed! Employer B forbidden from updating Employer A's applicant status.")

        # 14. Employer A closes internship
        print("\n[TEST 14] Employer A closes internship...")
        close_res = await client.post(
            f"/employer/internships/{internship_a_id}/close",
            headers=headers_a,
        )
        assert close_res.status_code == 200
        assert close_res.json()["is_active"] is False
        print("  Passed! Internship closed (is_active=False).")

        print("\n==================================================")
        print("ALL EMPLOYER PORTAL VALIDATION TESTS PASSED SUCCESSFULLY!")
        print("==================================================")

if __name__ == "__main__":
    asyncio.run(run_employer_tests())
