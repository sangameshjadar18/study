document.addEventListener("DOMContentLoaded", function () {
  // 1. Mobile sidebar toggle
  const sidebar = document.getElementById("scSidebar");
  const backdrop = document.getElementById("scSidebarBackdrop");
  const toggleBtn = document.getElementById("scSidebarToggle");

  function closeSidebar() {
    if (sidebar) sidebar.classList.remove("open");
    if (backdrop) backdrop.classList.remove("show");
  }

  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener("click", function () {
      sidebar.classList.toggle("open");
      if (backdrop) backdrop.classList.toggle("show");
    });
  }

  if (backdrop) {
    backdrop.addEventListener("click", closeSidebar);
  }

  // 2. Shared Delete Confirmation Modal
  const deleteModalEl = document.getElementById("confirmDeleteModal");
  if (deleteModalEl && window.bootstrap) {
    const deleteModal = new bootstrap.Modal(deleteModalEl);
    const deleteForm = document.getElementById("confirmDeleteForm");
    const deleteItemLabel = document.getElementById("confirmDeleteLabel");
    const deleteNextInput = document.getElementById("confirmDeleteNext");

    document.querySelectorAll("[data-delete-url]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        const url = btn.getAttribute("data-delete-url");
        const label = btn.getAttribute("data-delete-label") || "this record";
        const nextUrl = btn.getAttribute("data-delete-next") || "";
        if (deleteForm) deleteForm.setAttribute("action", url);
        if (deleteItemLabel) deleteItemLabel.textContent = label;
        if (deleteNextInput) deleteNextInput.value = nextUrl;
        deleteModal.show();
      });
    });
  }

  // 3. Auto-dismiss flash alerts after 5 seconds
  document.querySelectorAll(".sc-auto-alert").forEach(function (alertEl) {
    setTimeout(function () {
      if (window.bootstrap) {
        const bsAlert = bootstrap.Alert.getOrCreateInstance(alertEl);
        bsAlert.close();
      }
    }, 5000);
  });

  // 4. Demo credential quick-fill buttons on Login page
  document.querySelectorAll("[data-fill-email]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const emailInput = document.getElementById("loginEmail");
      const passInput = document.getElementById("loginPassword");
      if (emailInput) emailInput.value = btn.getAttribute("data-fill-email") || "";
      if (passInput) passInput.value = btn.getAttribute("data-fill-password") || "";
    });
  });

  // 5. Notice Details Modal population
  document.querySelectorAll("[data-notice-title]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const titleEl = document.getElementById("noticeDetailTitle");
      const metaEl = document.getElementById("noticeDetailMeta");
      const bodyEl = document.getElementById("noticeDetailBody");
      const priorityEl = document.getElementById("noticeDetailPriority");
      if (titleEl) titleEl.textContent = btn.getAttribute("data-notice-title") || "";
      if (metaEl) metaEl.textContent = btn.getAttribute("data-notice-meta") || "";
      if (bodyEl) bodyEl.textContent = btn.getAttribute("data-notice-body") || "";
      if (priorityEl) {
        const p = btn.getAttribute("data-notice-priority") || "Normal";
        priorityEl.textContent = p;
        priorityEl.className = "sc-badge-soft " + (
          p === "Urgent" ? "badge-urgent" : p === "Important" ? "badge-important" : "badge-normal"
        );
      }
    });
  });

  // 6. Edit Notice Modal population
  document.querySelectorAll("[data-edit-notice-url]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const form = document.getElementById("editNoticeForm");
      if (!form) return;
      form.setAttribute("action", btn.getAttribute("data-edit-notice-url"));
      document.getElementById("editNoticeTitle").value = btn.getAttribute("data-title") || "";
      document.getElementById("editNoticeDescription").value = btn.getAttribute("data-description") || "";
      document.getElementById("editNoticeCategory").value = btn.getAttribute("data-category") || "General";
      document.getElementById("editNoticePriority").value = btn.getAttribute("data-priority") || "Normal";
    });
  });

  // 7. Edit Event Modal population
  document.querySelectorAll("[data-edit-event-url]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const form = document.getElementById("editEventForm");
      if (!form) return;
      form.setAttribute("action", btn.getAttribute("data-edit-event-url"));
      document.getElementById("editEventTitle").value = btn.getAttribute("data-title") || "";
      document.getElementById("editEventDescription").value = btn.getAttribute("data-description") || "";
      document.getElementById("editEventDate").value = btn.getAttribute("data-date") || "";
      document.getElementById("editEventTime").value = btn.getAttribute("data-time") || "";
      document.getElementById("editEventVenue").value = btn.getAttribute("data-venue") || "";
      document.getElementById("editEventCategory").value = btn.getAttribute("data-category") || "Campus";
    });
  });

  // 8. Edit Timetable Modal population
  document.querySelectorAll("[data-edit-tt-url]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const form = document.getElementById("editTimetableForm");
      if (!form) return;
      form.setAttribute("action", btn.getAttribute("data-edit-tt-url"));
      document.getElementById("editTtSubject").value = btn.getAttribute("data-subject") || "";
      document.getElementById("editTtFaculty").value = btn.getAttribute("data-faculty") || "";
      document.getElementById("editTtClassroom").value = btn.getAttribute("data-classroom") || "";
      document.getElementById("editTtDay").value = btn.getAttribute("data-day") || "Monday";
      document.getElementById("editTtStart").value = btn.getAttribute("data-start") || "";
      document.getElementById("editTtEnd").value = btn.getAttribute("data-end") || "";
    });
  });

  // 9. Edit Study Task Modal population
  document.querySelectorAll("[data-edit-task-url]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const form = document.getElementById("editTaskForm");
      if (!form) return;
      form.setAttribute("action", btn.getAttribute("data-edit-task-url"));
      document.getElementById("editTaskTitle").value = btn.getAttribute("data-title") || "";
      document.getElementById("editTaskDescription").value = btn.getAttribute("data-description") || "";
      document.getElementById("editTaskDeadline").value = btn.getAttribute("data-deadline") || "";
      document.getElementById("editTaskPriority").value = btn.getAttribute("data-priority") || "Medium";
      document.getElementById("editTaskStatus").value = btn.getAttribute("data-status") || "Pending";
    });
  });
});
