if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/static/sw.js').catch(() => {});
  });
}

const form = document.querySelector('#booking-form');
const statusBox = document.querySelector('#status');
const phone = document.querySelector('#phone');

phone.addEventListener('input', () => {
  phone.value = phone.value.replace(/\D/g, '').slice(0, 10);
});

form.addEventListener('submit', async (event) => {
  event.preventDefault();

  const formData = new FormData(form);
  const payload = {
    vehicle_type: formData.get('vehicle_type'),
    name: formData.get('name'),
    phone: formData.get('phone'),
    model: formData.get('model'),
    reg: formData.get('reg'),
    services: formData.getAll('services'),
    issue: formData.get('issue'),
    district: formData.get('district'),
    town: formData.get('town'),
    address: formData.get('address'),
    date: formData.get('date'),
    slot: formData.get('slot'),
    where: formData.get('where')
  };

  statusBox.style.display = 'block';
  statusBox.className = '';
  statusBox.textContent = 'Saving your booking…';

  const submitButton = form.querySelector('button[type="submit"]');
  submitButton.disabled = true;

  try {
    const response = await fetch('/api/bookings', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(payload)
    });
    const result = await response.json().catch(() => ({
      ok: false,
      errors: ["The server returned an unexpected response."]
    }));

    if (!response.ok) {
      statusBox.className = 'error';
      statusBox.textContent = result.errors.join(' ');
      return;
    }

    statusBox.className = 'success';
    statusBox.replaceChildren();

    const title = document.createElement('b');
    title.textContent = `✅ Booking saved — ${result.booking_id}`;
    const copy = document.createElement('p');
    copy.textContent = 'Send the booking details to Janta Garage on WhatsApp to confirm.';
    const link = document.createElement('a');
    link.className = 'btn';
    link.href = result.whatsapp_url;
    link.target = '_blank';
    link.rel = 'noopener';
    link.textContent = 'Send on WhatsApp';

    statusBox.append(title, copy, link);
    statusBox.scrollIntoView({behavior: 'smooth', block: 'center'});
  } catch (error) {
    statusBox.className = 'error';
    statusBox.textContent = 'Could not save the booking. Please try again.';
  } finally {
    submitButton.disabled = false;
  }
});
