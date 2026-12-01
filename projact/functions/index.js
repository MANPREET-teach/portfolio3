const functions = require("firebase-functions");
const { defineSecret } = require("firebase-functions/params");
const { GoogleGenerativeAI } = require("@google/generative-ai");

const geminiApiKey = defineSecret("GEMINI_API_KEY");

exports.chat = functions.runWith({ secrets: [geminiApiKey] }).https.onRequest(async(req, res) => {
    // Browser se call allow karne ke liye (CORS)
    res.set('Access-Control-Allow-Origin', '*');
    res.set('Access-Control-Allow-Methods', 'GET, POST');
    res.set('Access-Control-Allow-Headers', 'Content-Type');

    if (req.method === 'OPTIONS') {
        return res.status(204).send('');
    }

    if (!geminiApiKey.value()) {
        console.error("GEMINI_API_KEY is not configured");
        return res.status(500).json({ error: "AI service is not configured" });
    }

    try {
        const userMessage = req.body.message;
        if (!userMessage) {
            return res.status(400).json({ error: "Message is required" });
        }

        const genAI = new GoogleGenerativeAI(geminiApiKey.value());
        const model = genAI.getGenerativeModel({ model: "gemini-pro" });

        // AI ko context dena
        const prompt = `You are the AI assistant for Manpreet Singh's portfolio.
        Manpreet is a Web Developer from Punjab, India specializing in HTML, CSS, JavaScript, and small business websites.
        Keep your answers short, professional, and helpful.
        User asks: ${userMessage}`;

        const result = await model.generateContent(prompt);
        const response = await result.response;

        res.json({ reply: response.text() });
    } catch (error) {
        console.error("Error:", error);
        res.status(500).json({ error: "Something went wrong with the AI." });
    }
});