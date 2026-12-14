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
      statusBox.textContent = result.errors?.join(' ') || 'Booking could not be saved.';
      statusBox.scrollIntoView({behavior: 'smooth', block: 'center'});
      return;
    }

    statusBox.className = 'success';
    statusBox.replaceChildren();

    const title = document.createElement('b');
    title.textContent = `Booking saved — ${result.booking_id}`;
    const copy = document.createElement('p');
    copy.textContent = 'Review the booking in WhatsApp, tap Send, then share your live location in the chat.';
    const whatsappLink = document.createElement('a');
    whatsappLink.href = result.whatsapp_url;
    whatsappLink.target = '_blank';
    whatsappLink.rel = 'noopener noreferrer';
    whatsappLink.className = 'btn';
    whatsappLink.textContent = 'Open WhatsApp to send booking';
    statusBox.append(title, copy, whatsappLink);
    statusBox.scrollIntoView({behavior: 'smooth', block: 'center'});
  } catch (error) {
    statusBox.className = 'error';
    statusBox.textContent = 'Could not reach the booking server. Check your connection and try again.';
    statusBox.scrollIntoView({behavior: 'smooth', block: 'center'});
  } finally {
    submitButton.disabled = false;
  }
});
