import asyncio
import time
import httpx
from httpx import ASGITransport, AsyncClient
from app.database import engine
from app.main import app

async def run_task2_tests():
    print("\n==================================================")
    print("STARTING TASK 2 (EXISTING FEATURES) VALIDATION TESTS")
    print("==================================================")

    ts = int(time.time())
    student_a_email = f"student_a_{ts}@university.edu"
    student_b_email = f"student_b_{ts}@university.edu"

    transport = ASGITransport(app=app)
    base_url = "http://test/api/v1"

    async with AsyncClient(transport=transport, base_url=base_url) as client:
        # 1. Register & Login Student A
        print("\n[TEST 1] Register & Login Student A...")
        reg_a = await client.post(
            "/auth/register",
            json={
                "full_name": "Student Alice",
                "email": student_a_email,
                "password": "Password123!",
                "role": "student",
            },
        )
        assert reg_a.status_code == 201
        login_a = await client.post(
            "/auth/login",
            json={"email": student_a_email, "password": "Password123!"},
        )
        assert login_a.status_code == 200
        token_a = login_a.json()["access_token"]
        headers_a = {"Authorization": f"Bearer {token_a}"}
        print("  Passed! Student A authenticated.")

        # 2. Register & Login Student B
        print("\n[TEST 2] Register & Login Student B...")
        reg_b = await client.post(
            "/auth/register",
            json={
                "full_name": "Student Bob",
                "email": student_b_email,
                "password": "Password123!",
                "role": "student",
            },
        )
        assert reg_b.status_code == 201
        login_b = await client.post(
            "/auth/login",
            json={"email": student_b_email, "password": "Password123!"},
        )
        assert login_b.status_code == 200
        token_b = login_b.json()["access_token"]
        headers_b = {"Authorization": f"Bearer {token_b}"}
        print("  Passed! Student B authenticated.")

        # 3. ONBOARDING: Student A updates profile & completes onboarding
        print("\n[TEST 3] ONBOARDING: Student A completes onboarding...")
        prof_update = await client.put(
            "/profile/me",
            headers=headers_a,
            json={
                "location": "New Delhi, India",
                "university": "Delhi University",
                "degree": "B.Sc Computer Science",
                "major": "Computer Science",
                "gpa": "8.8",
                "bio": "Passionate developer looking for AI opportunities",
                "skills": ["Python", "FastAPI", "React"],
                "is_onboarding_completed": True,
            },
        )
        assert prof_update.status_code == 200, f"Profile update failed: {prof_update.text}"
        data_a = prof_update.json()
        assert data_a["location"] == "New Delhi, India"
        assert data_a["is_onboarding_completed"] is True
        assert "Python" in data_a["skills"]
        print("  Passed! Student A profile updated & onboarding completed in DB.")

        # Re-fetch profile to ensure persistence after refresh
        get_prof_a = await client.get("/profile/me", headers=headers_a)
        assert get_prof_a.status_code == 200
        assert get_prof_a.json()["is_onboarding_completed"] is True
        assert get_prof_a.json()["location"] == "New Delhi, India"
        print("  Passed! Student A profile persistence verified.")

        # 4. SAVED INTERNSHIPS: List available internships
        print("\n[TEST 4] SAVED INTERNSHIPS: Fetch active internships...")
        internships_res = await client.get("/internships/")
        assert internships_res.status_code == 200
        items = internships_res.json()["items"]
        assert len(items) > 0, "No internships available for testing"
        target_internship_id = items[0]["id"]
        print(f"  Target Internship ID: {target_internship_id}")

        # Save internship for Student A
        save_res = await client.post(
            f"/saved/{target_internship_id}",
            headers=headers_a,
        )
        assert save_res.status_code == 200
        assert save_res.json()["internship_id"] == target_internship_id
        print("  Passed! Student A saved internship.")

        # Duplicate save idempotency test
        save_dup = await client.post(
            f"/saved/{target_internship_id}",
            headers=headers_a,
        )
        assert save_dup.status_code == 200
        print("  Passed! Duplicate save handled idempotently.")

        # Student A lists saved internships
        saved_list_a = await client.get("/saved/", headers=headers_a)
        assert saved_list_a.status_code == 200
        saved_items_a = saved_list_a.json()["items"]
        assert len(saved_items_a) == 1
        assert saved_items_a[0]["internship_id"] == target_internship_id
        print("  Passed! Student A sees saved internship.")

        # Multi-user isolation: Student B lists saved internships (should be empty)
        saved_list_b = await client.get("/saved/", headers=headers_b)
        assert saved_list_b.status_code == 200
        assert len(saved_list_b.json()["items"]) == 0
        print("  Passed! Multi-user isolation verified (Student B has 0 saved internships).")

        # Remove saved internship for Student A
        remove_res = await client.delete(
            f"/saved/{target_internship_id}",
            headers=headers_a,
        )
        assert remove_res.status_code == 200
        saved_list_after = await client.get("/saved/", headers=headers_a)
        assert len(saved_list_after.json()["items"]) == 0
        print("  Passed! Saved internship removed successfully.")

        # 5. NOTIFICATIONS: Fetch notifications & unread count
        print("\n[TEST 5] NOTIFICATIONS: Check unread count and read-all functionality...")
        unread_a = await client.get("/notifications/unread-count", headers=headers_a)
        assert unread_a.status_code == 200
        print(f"  Initial unread count for Student A: {unread_a.json()['count']}")

        # Mark all as read
        read_all_res = await client.patch("/notifications/read-all", headers=headers_a)
        assert read_all_res.status_code == 200
        unread_after = await client.get("/notifications/unread-count", headers=headers_a)
        assert unread_after.json()["count"] == 0
        print("  Passed! Mark-all-read endpoint executed and unread count is 0.")

        print("\n==================================================")
        print("ALL TASK 2 VALIDATION TESTS PASSED SUCCESSFULLY!")
        print("==================================================")

if __name__ == "__main__":
    asyncio.run(run_task2_tests())
