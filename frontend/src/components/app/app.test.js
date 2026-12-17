import { render, screen } from '@testing-library/react';
import App from './app';

test('renders learn react link', () => {
  render(<App />);
  const linkElement = screen.getByText(/вход/i);
  expect(linkElement).toBeInTheDocument();
});

test('redirects guests to sign in under the Kittygram prefix', () => {
  window.history.replaceState(null, '', '/kittygram');
  try {
    render(<App />);
    expect(window.location.pathname).toBe('/kittygram/signin');
    expect(screen.getByText(/вход/i)).toBeInTheDocument();
  } finally {
    window.history.replaceState(null, '', '/');
  }
});
