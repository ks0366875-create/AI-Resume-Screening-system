document.addEventListener('DOMContentLoaded', () => {
    const fileInput = document.querySelector('input[type="file"]');
    if (fileInput) {
        fileInput.addEventListener('change', () => {
            const count = fileInput.files.length;
            if (count > 0) {
                fileInput.title = `${count} file(s) selected`;
            }
        });
    }

    const screenForm = document.getElementById('screen-form');
    const apiResponse = document.getElementById('api-response');
    const apiResponseContent = document.getElementById('api-response-content');
    const apiResponseClose = document.getElementById('api-response-close');

    if (screenForm) {
        screenForm.addEventListener('submit', async (event) => {
            event.preventDefault();

            const formData = new FormData(screenForm);
            const resumes = formData.getAll('resumes');
            const payload = new FormData();
            const jobDescription = formData.get('job_description');

            if (!jobDescription || jobDescription.trim().length === 0) {
                alert('Please provide a job description.');
                return;
            }

            payload.append('job_description', jobDescription);
            resumes.forEach((file) => {
                if (file && file.name) {
                    payload.append('resumes', file);
                }
            });

            const response = await fetch('/api/screen', {
                method: 'POST',
                body: payload,
            });

            if (!response.ok) {
                const errorText = await response.text();
                apiResponseContent.innerHTML = `<p class="error-message">Error: ${errorText}</p>`;
                apiResponse.hidden = false;
                return;
            }

            const result = await response.json();
            apiResponseContent.innerHTML = `<pre>${JSON.stringify(result, null, 2)}</pre>`;
            apiResponse.hidden = false;
        });
    }

    if (apiResponseClose) {
        apiResponseClose.addEventListener('click', () => {
            apiResponse.hidden = true;
        });
    }
});
