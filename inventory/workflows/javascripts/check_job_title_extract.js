(function () {
  var jobTitle = $.job_title;

  if (jobTitle == null) {
    return { extracted_title: null };
  }

  jobTitle = jobTitle.replace(/[\"\\]/g, "").trim();

  var match = jobTitle.match(
    /Title -\s*([A-Za-z\- ]{1,100})(?=\s*(?:Cost Center|Department|[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}|$))/
  );

  if (match && match[1]) {
    return { extracted_title: match[1].trim() };
  }

  return { extracted_title: null };
})();
