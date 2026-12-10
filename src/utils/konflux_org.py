"""
Konflux organizational information/team structure.

The rule uses content of `Konflux Team Structure` sheet
from `SecureFlow: Team Structure and more` Google Sheet to determine
who are the approvers and in which projects the sign off tasks should
be created.

"""


class KonfluxOrganization:

    def __init__(self, organization_sheet_data: list) -> None:
        rows_with_teams = False
        self._components_to_approvers = {}
        self._components_to_projects = {}

        for row in organization_sheet_data:
            if row is None:
                continue

            # GPOs and architects are special category of approvers that
            # can give optional sign off for every feature
            if row[0] == "Konflux Approvers":
                self._components_to_approvers["optional"] = row[1].split(",")
                self._components_to_projects["optional"] = "KONFLUX"
                continue

            # The sheet is split between random info at the beginning
            # and team information in the rest of the file.
            # We have to find a place where the team information begins
            # and indexes where the info we care about is.
            if row[0] == "Team name":
                rows_with_teams = True
                for index, col in enumerate(row):
                    if col == "Jira Component":
                        index_component = index
                    elif col == "Product Owner (PO)":
                        index_po = index
                    elif col == "Tech Lead (TL)":
                        index_tl = index
                    elif col == "Jira Project Link":
                        index_project = index
                    elif col == "Approvers":
                        index_approvers = index
                    elif col == "Sign-off Project":
                        index_sign_off_project = index
                continue

            if not rows_with_teams:
                continue

            # Approvers column is used as an override in cases where PO and TL
            # are not the only people that should approve feature.
            if not row[index_approvers]:
                approvers = [row[index_po], row[index_tl]]
            else:
                approvers = row[index_approvers].split(",")

            # Sometimes the project for sign-offs is different than team's regular
            # project
            if row[index_sign_off_project]:
                project = row[index_sign_off_project]
            else:
                project = row[index_project]

            self._components_to_approvers[row[index_component]] = approvers
            self._components_to_projects[row[index_component]] = project

    def get_approvers_for_component(self, component: str):
        return self._components_to_approvers.get(component)

    def get_project_for_component(self, component: str):
        return self._components_to_projects.get(component)
