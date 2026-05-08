(function () {
  var oldTitle = $.old_job_title;
  var newTitle = $.new_job_title;

  var validTitles = Object.freeze([
    "Account Created",
    "Applied",
    "Verified",
    "Screened",
    "Rejected",
    "Work Ready",
    "Alumni",
    "Blacklisted",
    "Deleted",
    "Working"
  ]);

  if (!validTitles.includes(newTitle)) {
    return "invalid_job_title";
  }

  if (validTitles.includes(oldTitle) && oldTitle === newTitle) {
    return "same";
  }

  return "not_same";
})();
