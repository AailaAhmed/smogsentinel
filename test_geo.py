from core.geo import angle_diff_deg, bearing_deg, cone_polygon, haversine_km


def test_lahore_islamabad_about_270_km():
    d = haversine_km(31.5204, 74.3587, 33.6844, 73.0479)
    assert 260 <= d <= 285


def test_bearing_north_and_east():
    assert abs(bearing_deg(30, 70, 31, 70) - 0) < 0.5
    assert abs(bearing_deg(0, 70, 0, 71) - 90) < 0.5


def test_angle_diff_wraps():
    assert angle_diff_deg(350, 10) == 20
    assert angle_diff_deg(10, 350) == 20
    assert angle_diff_deg(0, 180) == 180


def test_cone_polygon_closed():
    poly = cone_polygon(31.5, 74.3, 90, 45, 100)
    assert poly[0] == poly[-1]
    assert len(poly) > 10
