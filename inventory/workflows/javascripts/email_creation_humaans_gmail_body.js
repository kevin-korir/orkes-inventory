(function () {
  var sender = $.sender_email;
  var to = $.actor_email;
  var actorName = $.actor_name;
  var firstName = $.new_hire_first_name;
  var lastName = $.new_hire_last_name;
  var workflowId = $.workflow_id;

  var subject = "New Hire Onboarding Notification - " + firstName + " " + lastName;

  var body =
    "Dear " +
    actorName +
    ",\n\n" +
    "We are pleased to inform you that a new hire onboarding process has been initiated for " +
    firstName +
    " " +
    lastName +
    ".\n\n" +
    "Workflow ID: " +
    workflowId +
    "\n\n" +
    "Please take the necessary actions to complete the onboarding process.\n\n" +
    "Best regards,\n" +
    "HR Onboarding Team";

  var emailContent = "From: " + sender + "\r\nTo: " + to + "\r\nSubject: " + subject + "\r\n\r\n" + body;

  var encoded = btoa(unescape(encodeURIComponent(emailContent)))
    .replace(/\+/g, "-")
    .replace(/\//g, "_")
    .replace(/=+$/, "");

  return { encoded_draft_email: encoded };
})();
