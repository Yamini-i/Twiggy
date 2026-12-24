from app import rules, service

def test_status_moves_forward():
    assert service.status_at(0) == "PLACED"
    assert service.status_at(200) == "PREPARING"
    assert service.status_at(9999) == "DELIVERED"

def test_milk_means_dairy():
    assert rules.clean_allergen("Milk") == "dairy"
    assert rules.clean_allergen("tree nuts") == "tree_nut"
