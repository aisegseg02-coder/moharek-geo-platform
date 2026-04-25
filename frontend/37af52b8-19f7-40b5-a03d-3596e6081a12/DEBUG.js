// Debug file to verify components are loading
// Add this to your browser console to test

console.log('=== Moharek GEO Platform Debug ===');

// Test 1: Check if localStorage is working
console.log('Test 1: localStorage');
localStorage.setItem('moharek_test', 'true');
console.log('✓ localStorage working:', localStorage.getItem('moharek_test'));

// Test 2: Check if components are mounted
console.log('\nTest 2: Component Detection');
const root = document.getElementById('root');
console.log('✓ Root element found:', !!root);
console.log('✓ Root has children:', root?.children.length > 0);

// Test 3: Check for OnboardingGuide
console.log('\nTest 3: OnboardingGuide');
const onboardingModal = document.querySelector('[class*="z-\\[9999\\]"]');
console.log('✓ Onboarding modal visible:', !!onboardingModal);

// Test 4: Check for AnalysisSection
console.log('\nTest 4: AnalysisSection');
const analysisSection = document.querySelector('[id="التحليل"]');
console.log('✓ Analysis section found:', !!analysisSection);

// Test 5: Check for UpgradePlans
console.log('\nTest 5: UpgradePlans');
const upgradePlans = document.querySelector('[class*="glass-card"]');
console.log('✓ Glass card elements found:', document.querySelectorAll('[class*="glass-card"]').length);

// Test 6: Simulate analysis
console.log('\nTest 6: Simulate Analysis');
const analyzeButton = document.querySelector('button[type="submit"]');
console.log('✓ Analyze button found:', !!analyzeButton);

// Test 7: Check Tailwind classes
console.log('\nTest 7: Tailwind Classes');
const brandBlue = window.getComputedStyle(document.documentElement).getPropertyValue('--brand-blue');
console.log('✓ Brand colors loaded:', !!document.querySelector('[class*="brand-blue"]'));

console.log('\n=== Debug Complete ===');
