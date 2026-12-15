from pyscaffold.extensions import list_from_entry_points

from pyscaffoldext.ds_template.extension import CustomExtension


def test_entry_point_is_registered():
    extensions = list_from_entry_points(filtering=lambda e: e.name == "ds_template")
    assert len(extensions) == 1
    extension = extensions[0]
    assert isinstance(extension, CustomExtension)
    assert extension.flag == "--ds-template"
