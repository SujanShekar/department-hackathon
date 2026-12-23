"""Unit tests for the reusable 3D avatar mapping and local GLB/GLTFLoader embed."""

from unittest.mock import patch

from poshanai.dashboard.avatar import (
    LOCAL_GLB_PATH,
    map_assessment_to_avatar_profile,
    render_3d_avatar,
    visual_bmi_band,
)


def test_avatar_fallback_when_assessment_missing():
    prof = map_assessment_to_avatar_profile(sex="female", bmi=None, bmi_category=None, activity_tier=None)
    assert prof.is_fallback is True
    assert prof.category == "Fit"
    assert prof.sex == "female"


def test_avatar_distinguishes_muscular_from_obese_using_activity():
    muscular = map_assessment_to_avatar_profile(
        sex="male",
        bmi=24.5,
        bmi_category="Overweight",
        activity_tier="heavy",
        workout_minutes=50,
        workout_days_per_week=5,
        workout_type="weights",
    )
    assert muscular.category == "Built / Muscular"

    sedentary = map_assessment_to_avatar_profile(
        sex="male",
        bmi=24.5,
        bmi_category="Overweight",
        activity_tier="sedentary",
        workout_minutes=0,
        workout_days_per_week=0,
        workout_type="walking",
    )
    assert sedentary.category == "Obese"


def test_avatar_underweight_and_normal_profiles():
    slim = map_assessment_to_avatar_profile(sex="female", bmi=17.8, bmi_category="Underweight", activity_tier="sedentary")
    assert slim.category == "Slim"

    fit = map_assessment_to_avatar_profile(sex="male", bmi=21.5, bmi_category="Normal", activity_tier="moderate")
    assert fit.category == "Fit"


def test_glb_embed_contains_required_groups_and_offline_loader():
    assert LOCAL_GLB_PATH.exists()
    prof = map_assessment_to_avatar_profile(sex="male", bmi=31.0, bmi_category="Obese", activity_tier="sedentary")
    with patch("poshanai.dashboard.avatar.components.html") as mock_html:
        render_3d_avatar(prof, height_px=430, bmi=31.0, weight_kg=92.0)
        assert mock_html.called
        html_str = mock_html.call_args.args[0]
        assert "GLTFLoader" in html_str
        assert "glbBase64" in html_str
        for group_name in ("Torso", "Abdomen", "Hips", "LeftArm", "RightArm", "LeftLeg", "RightLeg"):
            assert group_name in html_str
    assert visual_bmi_band(29.0) == "Obese"
