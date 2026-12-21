
import requests
import streamlit as st


# ============================================================
# FIREBASE CONFIGURATION
# ============================================================

FIREBASE_API_KEY = st.secrets["FIREBASE_API_KEY"]

BASE_URL = "https://identitytoolkit.googleapis.com/v1/accounts"


# ============================================================
# COMMON FIREBASE REQUEST
# ============================================================

def send_request(endpoint, payload):

    url = f"{BASE_URL}:{endpoint}?key={FIREBASE_API_KEY}"

    try:

        response = requests.post(
            url,
            json=payload,
            timeout=20
        )

        data = response.json()

        if response.ok:

            return {
                "success": True,
                "data": data
            }

        error = data.get(
            "error", {}
        ).get(
            "message",
            "Authentication failed."
        )

        return {
            "success": False,
            "error": error
        }

    except requests.RequestException as error:

        return {
            "success": False,
            "error": f"Unable to connect to Firebase: {error}"
        }

    except ValueError:

        return {
            "success": False,
            "error": "Invalid response received from Firebase."
        }


# ============================================================
# SIGNUP USER
# ============================================================

def signup_user(email, password, display_name):

    # Step 1: Create Firebase account

    result = send_request(
        "signUp",
        {
            "email": email,
            "password": password,
            "returnSecureToken": True
        }
    )

    if not result["success"]:
        return result

    account = result["data"]

    token = account.get("idToken")

    # Step 2: Save full name in Firebase Authentication

    profile_result = send_request(
        "update",
        {
            "idToken": token,
            "displayName": display_name,
            "returnSecureToken": True
        }
    )

    # Account was created, but profile update failed

    if not profile_result["success"]:

        return {
            "success": True,
            "data": {
                "localId": account.get("localId", ""),
                "uid": account.get("localId", ""),
                "email": account.get("email", email),
                "displayName": display_name,
                "idToken": token,
                "refreshToken": account.get("refreshToken", "")
            },
            "warning": (
                "Account created, but the profile name "
                "could not be saved to Firebase. "
                "Please update your profile later."
            )
        }

    updated = profile_result["data"]

    # Step 3: Return consistent user data

    user_data = {
        "localId": updated.get(
            "localId",
            account.get("localId", "")
        ),
        "uid": updated.get(
            "localId",
            account.get("localId", "")
        ),
        "email": updated.get(
            "email",
            email
        ),
        "displayName": updated.get(
            "displayName",
            display_name
        ),
        "idToken": updated.get(
            "idToken",
            token
        ),
        "refreshToken": updated.get(
            "refreshToken",
            account.get("refreshToken", "")
        )
    }

    return {
        "success": True,
        "data": user_data
    }


# ============================================================
# LOGIN USER
# ============================================================

def login_user(email, password):

    # Step 1: Verify email and password

    result = send_request(
        "signInWithPassword",
        {
            "email": email,
            "password": password,
            "returnSecureToken": True
        }
    )

    if not result["success"]:
        return result

    account = result["data"]

    token = account.get("idToken")

    # Step 2: Fetch saved Firebase profile details

    profile_result = send_request(
        "lookup",
        {
            "idToken": token
        }
    )

    display_name = ""

    firebase_uid = account.get("localId", "")

    if profile_result["success"]:

        users = profile_result["data"].get(
            "users",
            []
        )

        if users:

            firebase_user = users[0]

            display_name = firebase_user.get(
                "displayName",
                ""
            )

            firebase_uid = firebase_user.get(
                "localId",
                firebase_uid
            )

    # Step 3: Prepare complete user information

    user_data = {
        "localId": firebase_uid,
        "uid": firebase_uid,
        "email": account.get(
            "email",
            email
        ),
        "displayName": display_name,
        "idToken": token,
        "refreshToken": account.get(
            "refreshToken",
            ""
        )
    }

    return {
        "success": True,
        "data": user_data
    }


# ============================================================
# UPDATE DISPLAY NAME
# ============================================================

def update_display_name(id_token, display_name):

    result = send_request(
        "update",
        {
            "idToken": id_token,
            "displayName": display_name,
            "returnSecureToken": True
        }
    )

    if not result["success"]:
        return result

    data = result["data"]

    return {
        "success": True,
        "data": {
            "displayName": data.get(
                "displayName",
                display_name
            ),
            "idToken": data.get(
                "idToken",
                id_token
            ),
            "refreshToken": data.get(
                "refreshToken",
                ""
            )
        }
    }


# ============================================================
# CHANGE PASSWORD
# ============================================================

def change_password(email, current_password, new_password):

    # Step 1: Verify current password

    login_result = send_request(
        "signInWithPassword",
        {
            "email": email,
            "password": current_password,
            "returnSecureToken": True
        }
    )

    if not login_result["success"]:

        return {
            "success": False,
            "error": (
                "Current password is incorrect. "
                "Please try again."
            )
        }

    fresh_token = login_result["data"].get(
        "idToken"
    )

    # Step 2: Update password

    update_result = send_request(
        "update",
        {
            "idToken": fresh_token,
            "password": new_password,
            "returnSecureToken": True
        }
    )

    if not update_result["success"]:
        return update_result

    data = update_result["data"]

    return {
        "success": True,
        "data": {
            "idToken": data.get(
                "idToken",
                fresh_token
            ),
            "refreshToken": data.get(
                "refreshToken",
                ""
            )
        }
    }


