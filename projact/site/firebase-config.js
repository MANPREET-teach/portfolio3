import { initializeApp } from "https://www.gstatic.com/firebasejs/10.8.0/firebase-app.js";
import { getAuth } from "https://www.gstatic.com/firebasejs/10.8.0/firebase-auth.js";
import { getFirestore } from "https://www.gstatic.com/firebasejs/10.8.0/firebase-firestore.js";

const firebaseConfig = {
    apiKey: "AIzaSyDt4eyJhk-XzSFaBiMftRQJZpQFFRLpAos",
    authDomain: "manpreet-portfolio-733d3.firebaseapp.com",
    projectId: "manpreet-portfolio-733d3",
    storageBucket: "manpreet-portfolio-733d3.firebasestorage.app",
    messagingSenderId: "369626658405",
    appId: "1:369626658405:web:b4e28252edd18052fdf88c"
};

const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);
export const db = getFirestore(app);