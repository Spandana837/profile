from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Count
from .models import DetectionHistory

import pandas as pd
import os
import joblib
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score


# -------------------------------------------------------------
# USER REGISTRATION
# -------------------------------------------------------------
def register_user(request):
    if request.method == "POST":
        username = request.POST.get("username")
        email = request.POST.get("email")
        password = request.POST.get("password")

        # email must be unique
        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already registered")
            return redirect("register")

        User.objects.create_user(username=username, email=email, password=password)
        messages.success(request, "Account created successfully! Please login.")
        return redirect("login")

    return render(request, "register.html")


# -------------------------------------------------------------
# USER LOGIN (username or email)
# -------------------------------------------------------------
def user_login(request):
    if request.method == "POST":
        user_input = request.POST.get("username")
        password = request.POST.get("password")

        # allow email login
        try:
            user_obj = User.objects.get(email=user_input)
            username = user_obj.username
        except:
            username = user_input

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            return redirect("fake_profile_page")
        else:
            messages.error(request, "Invalid username/email or password")

    return render(request, "login.html")


# -------------------------------------------------------------
# LOGOUT
# -------------------------------------------------------------
def user_logout(request):
    logout(request)
    return redirect("login")


# -------------------------------------------------------------
# FAKE PROFILE DETECTION
# -------------------------------------------------------------
@login_required(login_url='login')
def fake_profile_page(request):
    result = None

    if request.method == "POST":
        # 1. Read input
        scraped = {
            "profile_pic": float(request.POST.get("profile_pic", 0)),
            "username_length": float(request.POST.get("username_length", 0)),
            "fullname_words": float(request.POST.get("fullname_words", 0)),
            "fullname_length": float(request.POST.get("fullname_length", 0)),
            "username_same": float(request.POST.get("username_same", 0)),
            "description_length": float(request.POST.get("description_length", 0)),
            "external_URL": float(request.POST.get("external_URL", 0)),
            "private": float(request.POST.get("private", 0)),
            "posts": float(request.POST.get("posts", 0)),
            "followers": float(request.POST.get("followers", 0)),
            "follows": float(request.POST.get("follows", 0)),
        }

        # 2. Model load or train
        project_root = os.path.dirname(os.path.dirname(__file__))
        model_path = os.path.join(project_root, "instagram_model.joblib")
        model = None

        if os.path.exists(model_path):
            model = joblib.load(model_path)
        else:
            train_csv = os.path.join(os.path.dirname(__file__), "train.csv")
            df = pd.read_csv(train_csv)

            X = df.drop(columns=["fake"])
            y = df["fake"]

            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42
            )

            model = RandomForestClassifier(
                n_estimators=100, random_state=42, class_weight="balanced"
            )
            model.fit(X_train, y_train)
            joblib.dump(model, model_path)

        # 3. Feature names match training dataset
        model_feature_names = [
            "profile pic",
            "nums/length username",
            "fullname words",
            "nums/length fullname",
            "name==username",
            "description length",
            "external URL",
            "private",
            "#posts",
            "#followers",
            "#follows",
        ]

        scraped_to_model = {
            "profile pic": scraped["profile_pic"],
            "nums/length username": scraped["username_length"],
            "fullname words": scraped["fullname_words"],
            "nums/length fullname": scraped["fullname_length"],
            "name==username": scraped["username_same"],
            "description length": scraped["description_length"],
            "external URL": scraped["external_URL"],
            "private": scraped["private"],
            "#posts": scraped["posts"],
            "#followers": scraped["followers"],
            "#follows": scraped["follows"],
        }

        input_df = pd.DataFrame([scraped_to_model], columns=model_feature_names)

        # 4. Predict
        pred = model.predict(input_df)
        result = "Fake" if pred[0] == 1 else "Genuine"

        # 5. Save history
        DetectionHistory.objects.create(
            user=request.user,
            profile_pic=scraped["profile_pic"],
            username_length=scraped["username_length"],
            fullname_words=scraped["fullname_words"],
            fullname_length=scraped["fullname_length"],
            username_same=scraped["username_same"],
            description_length=scraped["description_length"],
            external_URL=scraped["external_URL"],
            private=scraped["private"],
            posts=scraped["posts"],
            followers=scraped["followers"],
            follows=scraped["follows"],
            result=result,
        )

    return render(request, "fake_profile_page.html", {"result": result})


# -------------------------------------------------------------
# ANALYTICS PAGE
# -------------------------------------------------------------
@login_required(login_url='login')
def analytics(request):
    from django.db.models.functions import TruncDate

    # pie chart
    data = DetectionHistory.objects.values("result").annotate(total=Count("result"))
    labels = [d["result"] for d in data]
    counts = [d["total"] for d in data]

    # line chart
    date_data = (
        DetectionHistory.objects.annotate(date=TruncDate("created_at"))
        .values("date")
        .annotate(count=Count("id"))
        .order_by("date")
    )

    date_labels = [str(d["date"]) for d in date_data]
    date_counts = [d["count"] for d in date_data]

    # model accuracy
    project_root = os.path.dirname(os.path.dirname(__file__))
    model_path = os.path.join(project_root, "instagram_model.joblib")
    train_csv = os.path.join(os.path.dirname(__file__), "train.csv")

    accuracy = None

    if os.path.exists(model_path) and os.path.exists(train_csv):
        model = joblib.load(model_path)
        df = pd.read_csv(train_csv)
        X = df.drop(columns=["fake"])
        y_true = df["fake"]
        y_pred = model.predict(X)
        accuracy = round(accuracy_score(y_true, y_pred) * 100, 2)

    return render(
        request,
        "analytics.html",
        {
            "labels": labels,
            "counts": counts,
            "date_labels": date_labels,
            "date_counts": date_counts,
            "accuracy": accuracy,
        },
    )
