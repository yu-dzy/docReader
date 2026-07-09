def test_askdocs_package_is_importable() -> None:
    import askdocs

    assert askdocs.__version__ == "0.1.0"
