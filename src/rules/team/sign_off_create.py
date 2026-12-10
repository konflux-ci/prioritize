"""
Create sign off tasks that are missing.

We detect missing sign off by getting a list of approvers
based on components set on the Feature. We then check if for all
of the approvers we should have we found a sign off task.
If not, then we will create it.

"""

from atlassian import Jira

sign_off_task_summary = "Review requirements for {parent_key} - {assignee}"
optional_sign_off_task_summary = (
    "[OPTIONAL] Review requirements for {parent_key} - {assignee}"
)
sign_off_task_description = (
    "Please mark this issue closed once you are done reviewing."
    " Marking this issue as closed will be considered as your Ack "
    "for the feature refinement doc mentioned in the parent feature."
)


def _create_sign_off_task(
    jira_client: Jira, parent: str, summary: str, assignee: str, project: str
):
    # Create a sign off task
    created_issue = jira_client.issue_create(
        {
            "summary": summary.format(parent_key=parent, assignee=assignee),
            "description": sign_off_task_description,
            "project": {"key": project},
            "issuetype": {"name": "Task"},
        }
    )
    # Link it to the Feature you want the sign off for
    jira_client.create_issue_link(
        {
            "type": {"name": "Informs"},
            "inwardIssue": {"key": parent},
            "outwardIssue": {"key": created_issue["key"]},
        }
    )
    # Assign the sign off issue
    user_data = jira_client.user_find_by_user_string(query=assignee)
    if user_data:
        account_id = user_data[0]["accountId"]
        jira_client.assign_issue(created_issue["key"], account_id)
        jira_client.issue_add_watcher(created_issue["key"], account_id)


def check_if_sign_offs_exist(
    issue: dict, context: dict, dry_run: bool, ignore: str = ""
) -> None:
    if issue["fields"]["status"]["name"] != "Pending Approval":
        return

    jira_client = context["jira_client"]
    konflux_org = context["konflux_org"]
    if not konflux_org:
        print("   No organizational data!")
        return

    # Based on the components set on the feature, we create a list of assignees
    # for which sign-off tasks schould exist.
    sign_off_tasks_expected = {}
    for component_object in issue["fields"]["components"]:
        component = component_object["name"]
        component_approvers = konflux_org.get_approvers_for_component(component)
        if not component_approvers:
            continue
        for approver in component_approvers:
            sign_off_tasks_expected[approver] = konflux_org.get_project_for_component(
                component
            )

    # Gather all existing sign off tasks
    # We will use assignees to determine, if all sign-off tasks that should exist, exist.
    sign_off_existing_assignees = set()
    for related_issue in issue["fields"]["issuelinks"]:
        if related_issue["type"]["name"] == "Informs":
            link_type = (
                "inwardIssue" if "inwardIssue" in related_issue else "outwardIssue"
            )
            related_issue_data = jira_client.get_issue(related_issue[link_type]["key"])
            if not related_issue_data["fields"].get("assignee"):
                continue
            sign_off_existing_assignees.add(
                related_issue_data["fields"]["assignee"]["displayName"]
            )

    # Checks if all sign-off tasks that schould exist, exist, using assignes.
    for expected_assignee in sign_off_tasks_expected:
        if expected_assignee in sign_off_existing_assignees:
            continue
        print("   Missing sign-off for {}".format(expected_assignee))
        if not dry_run:
            _create_sign_off_task(
                jira_client,
                issue["key"],
                sign_off_task_summary,
                expected_assignee,
                sign_off_tasks_expected[expected_assignee],
            )

    for expected_assignee in konflux_org.get_approvers_for_component("optional"):
        if expected_assignee in sign_off_existing_assignees:
            continue
        print("   Missing optional sign-off for {}".format(expected_assignee))
        if not dry_run:
            _create_sign_off_task(
                jira_client,
                issue["key"],
                optional_sign_off_task_summary,
                expected_assignee,
                konflux_org.get_project_for_component("optional"),
            )
