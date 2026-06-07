from prompt_change_auditor.parser import discover_prompt_files, extract_variables


def test_extract_variables_multiple_styles():
    content = "Hello {{ user_name }}, return {format} for $task_id and {{profile.id}}."
    assert extract_variables(content) == ["format", "profile.id", "task_id", "user_name"]


def test_discover_prompt_files_filters_extensions(tmp_path):
    prompt = tmp_path / "agent.prompt"
    prompt.write_text("Hi {{name}}", encoding="utf-8")
    ignored = tmp_path / "script.py"
    ignored.write_text("name = 1", encoding="utf-8")

    assert discover_prompt_files([str(tmp_path)]) == [str(prompt.resolve())]
