
const { Builder, By, until } = require("selenium-webdriver");
const assert = require("assert");
const fs = require("fs");
const path = require("path");

const BASE_URL = "http://127.0.0.1:5173/";
const EMAIL = "alice@reservehub.local";
const PASSWORD = "Customer@123";

const SCREENSHOT_DIR = path.join(__dirname, "screenshots");
const LOG_FILE = path.join(__dirname, "execution_log.txt");

if (!fs.existsSync(SCREENSHOT_DIR)) {
    fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });
}

fs.writeFileSync(LOG_FILE, "");

let driver;
let passed = 0;
let failed = 0;

function log(message) {
    const timestamp = new Date().toLocaleString();
    const entry = `${timestamp} - ${message}`;

    console.log(entry);
    fs.appendFileSync(LOG_FILE, entry + "\n");
}

async function saveScreenshot(fileName) {
    const image = await driver.takeScreenshot();
    const filePath = path.join(SCREENSHOT_DIR, fileName);

    fs.writeFileSync(filePath, image, "base64");
    log(`Screenshot saved: ${fileName}`);
}

async function openLoginPage() {
    await driver.get(BASE_URL);

    const emailInput = await driver.wait(
        async () => {
            const inputs = await driver.findElements(
                By.css('input[type="email"]')
            );

            if (inputs.length > 0 && await inputs[0].isDisplayed()) {
                return inputs[0];
            }

            return false;
        },
        10000
    ).catch(async () => {
        const loginButton = await driver.wait(
            until.elementLocated(
                By.xpath("//button[contains(., 'LOGIN')]")
            ),
            10000
        );

        await loginButton.click();

        return await driver.wait(
            until.elementLocated(By.css('input[type="email"]')),
            10000
        );
    });

    return emailInput;
}

async function runTest(testName, testFunction, screenshotName) {
    log(`${testName}: started`);

    try {
        await testFunction();

        await saveScreenshot(screenshotName);

        passed++;
        log(`${testName} PASSED`);
    } catch (error) {
        failed++;

        log(`${testName} FAILED: ${error.message}`);

        try {
            await saveScreenshot(
                screenshotName.replace(".png", "-failed.png")
            );
        } catch (screenshotError) {
            log(`Could not save failure screenshot: ${screenshotError.message}`);
        }
    }
}

async function main() {
    try {
        driver = await new Builder()
            .forBrowser("chrome")
            .build();

        await driver.manage().window().maximize();

        await driver.manage().setTimeouts({
            implicit: 0,
            pageLoad: 30000,
            script: 15000
        });

        // TEST 1: Room Listing
        await runTest(
            "TEST 1: Room listing",
            async () => {
                await driver.get(BASE_URL);

                const exploreButton = await driver.wait(
                    until.elementLocated(
                        By.xpath("//button[contains(., 'Explore Rooms')]")
                    ),
                    15000
                );

                await exploreButton.click();

                await driver.wait(
                    async () => {
                        const bodyText = await driver.findElement(
                            By.css("body")
                        ).getText();

                        return bodyText.toLowerCase().includes("room");
                    },
                    15000
                );

                const bodyText = await driver.findElement(
                    By.css("body")
                ).getText();

                assert(
                    bodyText.toLowerCase().includes("room"),
                    "Room listing was not displayed"
                );

                log("Room listing displayed successfully");
            },
            "01-room-listing.png"
        );

        // TEST 2: Invalid Login
        await runTest(
            "TEST 2: Invalid login",
            async () => {
                const emailInput = await openLoginPage();

                const passwordInput = await driver.findElement(
                    By.css('input[type="password"]')
                );

                await emailInput.clear();
                await emailInput.sendKeys("wronguser@example.com");

                await passwordInput.clear();
                await passwordInput.sendKeys("WrongPassword123");

                const submitButton = await driver.findElement(
                    By.css('button[type="submit"]')
                );

                await submitButton.click();

                const errorMessage = await driver.wait(
                    until.elementLocated(By.css(".form-error")),
                    15000
                );

                await driver.wait(
                    until.elementIsVisible(errorMessage),
                    10000
                );

                const errorText = await errorMessage.getText();

                assert(
                    errorText.trim().length > 0,
                    "Expected an error message for invalid login"
                );

                log(`Invalid login correctly rejected: ${errorText}`);
            },
            "02-invalid-login.png"
        );

        // TEST 3: Successful Login
        await runTest(
            "TEST 3: Successful login",
            async () => {
                const emailInput = await openLoginPage();

                const passwordInput = await driver.findElement(
                    By.css('input[type="password"]')
                );

                await emailInput.clear();
                await emailInput.sendKeys(EMAIL);

                await passwordInput.clear();
                await passwordInput.sendKeys(PASSWORD);

                const submitButton = await driver.findElement(
                    By.css('button[type="submit"]')
                );

                await submitButton.click();

                const logoutButton = await driver.wait(
                    until.elementLocated(
                        By.css('button[aria-label="Log out"]')
                    ),
                    15000
                );

                await driver.wait(
                    until.elementIsVisible(logoutButton),
                    10000
                );

                assert(
                    await logoutButton.isDisplayed(),
                    "Logout button was not displayed after successful login"
                );

                log("Successful login verified");
            },
            "03-successful-login.png"
        );

    } catch (error) {
        log(`FATAL ERROR: ${error.message}`);
    } finally {
        log("--------------------------------");
        log(`TOTAL TESTS: ${passed + failed}`);
        log(`PASSED: ${passed}`);
        log(`FAILED: ${failed}`);
        log("--------------------------------");

        if (driver) {
            await driver.quit();
        }
    }
}

main();
