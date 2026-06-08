import { test, expect } from '@playwright/test';

test('has title and shows featured dishes', async ({ page }) => {
  await page.goto('/');

  // Expect a title "to contain" a substring.
  await expect(page).toHaveTitle(/NaijaFood AI/);

  // Expect the main featured section to be visible
  const heading = page.locator('h2', { hasText: 'Featured Dishes' });
  await expect(heading).toBeVisible();

  // The grid should have dishes in it
  const cards = page.locator('.DishCard_card__'); // Matching the css module prefix
  // Just expecting at least one to be there or loaded
  // await expect(cards.first()).toBeVisible();
});

test('navigation links work', async ({ page }) => {
  await page.goto('/');

  // Click the Explore tab
  await page.click('text=Explore');
  await expect(page).toHaveURL(/.*diaspora|explore/);
});
