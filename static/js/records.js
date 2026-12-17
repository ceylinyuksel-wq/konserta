const editor = document.getElementById("record-editor");
const editorForm = editor.querySelector("form");
const editorTitle = editor.querySelector("[data-modal-title]");
const createAction = editorForm.getAttribute("action");
const createTitle = editorTitle.textContent;

editor.addEventListener("show.bs.modal", ({ relatedTarget }) => {
  const action = relatedTarget?.dataset.action;
  const values = action ? JSON.parse(relatedTarget.dataset.values) : {};

  editorForm.reset();
  editorForm.action = action || createAction;
  editorTitle.textContent = action ? createTitle.replace("Add ", "Edit ") : createTitle;

  for (const field of editorForm.elements) {
    if (!Object.hasOwn(values, field.name)) continue;
    if (field.type === "checkbox") {
      field.checked = values[field.name].map(String).includes(field.value);
    } else {
      field.value = values[field.name];
    }
  }
});

const deleteDialog = document.getElementById("record-delete");
deleteDialog.addEventListener("show.bs.modal", ({ relatedTarget }) => {
  deleteDialog.querySelector("form").action = relatedTarget.dataset.action;
  deleteDialog.querySelector("[data-delete-label]").textContent = relatedTarget.dataset.label;
});
