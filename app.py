from flask import Flask, request, jsonify, render_template_string
from pymongo import MongoClient
import os
import logging
from datetime import datetime

app = Flask(__name__)

# MongoDB connection
MONGO_URI = os.getenv('MONGO_URI', 'mongodb://cbdcuser:password123@localhost:27017/cbdcapp')
client = MongoClient(MONGO_URI)
db = client.cbdcapp

# Home route
@app.route('/')
def home():
    return jsonify({
        "message": "Hello from CBDC App!",
        "service": "Central Bank Digital Currency Transfer System",
        "status": "operational"
    })

# Health check
@app.route('/health')
def health():
    try:
        # Test database connection
        db.admin.command('ping')
        return jsonify({
            "status": "healthy", 
            "database": "connected",
            "timestamp": datetime.utcnow().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "unhealthy", 
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }), 500

# Transfer form route
@app.route('/transfer-form', methods=['GET'])
def transfer_form():
    html_form = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>CBDC Transfer Form yes</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; }
            form { max-width: 400px; }
            label { display: block; margin: 10px 0 5px 0; }
            input { width: 100%; padding: 8px; margin-bottom: 10px; }
            input[type="submit"] { background-color: #4CAF50; color: white; padding: 10px 20px; border: none; cursor: pointer; }
        </style>
    </head>
    <body>
        <h1>CBDC Transfer Form</h1>
        <form method="POST" action="/transfer">
            <label>From Account:</label>
            <input type="text" name="from_account" required>
            
            <label>To Account:</label>
            <input type="text" name="to_account" required>
            
            <label>Amount (CBDC):</label>
            <input type="number" name="amount" step="0.01" required>
            
            <label>Purpose:</label>
            <input type="text" name="purpose" placeholder="Transfer purpose">
            
            <input type="submit" value="Transfer">
        </form>
    </body>
    </html>
    """
    return render_template_string(html_form)

# Transfer endpoint
@app.route('/transfer', methods=['POST'])
def transfer():
    try:
        from_account = request.form.get('from_account')
        to_account = request.form.get('to_account')
        amount = float(request.form.get('amount'))
        purpose = request.form.get('purpose', 'Transfer')
        
        # Store transfer in database
        transfer_record = {
            'from_account': from_account,
            'to_account': to_account,
            'amount': amount,
            'purpose': purpose,
            'timestamp': datetime.utcnow(),
            'status': 'completed'
        }
        
        result = db.transfers.insert_one(transfer_record)
        
        return jsonify({
            "message": "Transfer completed successfully",
            "transaction_id": str(result.inserted_id),
            "from": from_account,
            "to": to_account,
            "amount": amount,
            "timestamp": transfer_record['timestamp'].isoformat()
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# List transfers
@app.route('/transfers', methods=['GET'])
def list_transfers():
    try:
        transfers = list(db.transfers.find({}, {'_id': 0}))
        for transfer in transfers:
            transfer['timestamp'] = transfer['timestamp'].isoformat()
        return jsonify({
            "transfers": transfers,
            "count": len(transfers)
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Account balance endpoint
@app.route('/balance/<account_id>', methods=['GET'])
def get_balance(account_id):
    try:
        # Calculate balance from transfers
        outgoing = db.transfers.aggregate([
            {"$match": {"from_account": account_id}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ])
        
        incoming = db.transfers.aggregate([
            {"$match": {"to_account": account_id}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ])
        
        outgoing_total = list(outgoing)[0]['total'] if list(outgoing) else 0
        incoming_total = list(incoming)[0]['total'] if list(incoming) else 0
        
        balance = incoming_total - outgoing_total
        
        return jsonify({
            "account_id": account_id,
            "balance": balance,
            "currency": "CBDC",
            "timestamp": datetime.utcnow().isoformat()
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
