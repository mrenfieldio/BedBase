export const getDashboardPath = (user, memberships = []) => {

  switch (user.account_type) {

    case "PLATFORM_ADMIN":
      return "/admin/dashboard";

    case "OWNER":
      return "/owner/dashboard";

    case "STAFF": {
      const activeMemberships = memberships.filter(
        (membership) => membership.is_active
      );

      if (activeMemberships.length === 0) {
        return "/staff/dashboard";
      }

      // If the user has different roles across properties,
      // we should show a property selection page.
      if (activeMemberships.length > 1) {
        return "/staff/select-property";
      }

      const role = activeMemberships[0].role;

      if (role === "MANAGER") {
        return "/manager/dashboard";
      }

      if (role === "ACCOUNTANT") {
        return "/accountant/dashboard";
      }

      return "/staff/dashboard";
    }

    case "RESIDENT":
      return "/resident/dashboard";

    default:
      return "/";
  }
};