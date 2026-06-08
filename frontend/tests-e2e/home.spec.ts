import { test, expect } from '@playwright/test';

test('has title and shows the dish explorer', async ({ page }) => {
  await page.goto('/');

  // Expect a title "to contain" a substring.
  await expect(page).toHaveTitle(/NaijaFood AI/);

  // Expect the main dish explorer to be visible
  const heading = page.locator('h2', { hasText: 'Explore Nigerian Cuisine' });
  await expect(heading).toBeVisible();

  // The grid should have dishes in it
  await expect(page.locator('body')).toContainText('Jollof');
});

test('navigation links work', async ({ page }) => {
  await page.goto('/');

  // Click the Explore tab
  await page.click('text=Explore');
  await expect(page).toHaveURL(/.*diaspora|explore/);
});
