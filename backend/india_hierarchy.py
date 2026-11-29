"""
National Administrative & Population Hierarchy of India (28 States + 8 Union Territories).
Includes official state/UT types, total district counts (approx. 802 nationwide),
population figures, and district lists for State -> District grievance routing.
"""

INDIA_REGIONS = {
    # ==================== 28 STATES ====================
    "Andhra Pradesh": {
        "type": "State", "code": "AP", "capital": "Amaravati", "population": 49577103, "total_districts": 28,
        "districts": ["Visakhapatnam", "Vijayawada (NTR)", "Guntur", "Tirupati", "Kurnool", "Nellore", "Kakinada", "East Godavari", "West Godavari", "Ananthapuramu", "Chittoor", "Kadapa (YSR)", "Srikakulam", "Vizianagaram", "Prakasam", "Eluru", "Palnadu", "Bapatla", "Anakapalli", "Konaseema", "Nandyal", "Annamayya", "Sri Sathya Sai", "Alluri Sitharama Raju", "Parvathipuram Manyam", "Krishna"],
    },
    "Arunachal Pradesh": {
        "type": "State", "code": "AR", "capital": "Itanagar", "population": 1383727, "total_districts": 27,
        "districts": ["Itanagar (Capital Complex)", "Tawang", "West Kameng", "East Kameng", "Papum Pare", "Lower Subansiri", "Upper Subansiri", "West Siang", "East Siang", "Changlang", "Tirap", "Lohit", "Namsai", "Anjaw", "Dibang Valley", "Lower Dibang Valley"],
    },
    "Assam": {
        "type": "State", "code": "AS", "capital": "Dispur", "population": 31205576, "total_districts": 35,
        "districts": ["Kamrup Metropolitan (Guwahati)", "Kamrup", "Dibrugarh", "Jorhat", "Silchar (Cachar)", "Nagaon", "Sonitpur", "Tinsukia", "Barpeta", "Dhubri", "Goalpara", "Golaghat", "Sivasagar", "Lakhimpur", "Bongaigaon", "Kokrajhar", "Karbi Anglong", "Majuli", "Darrang", "Nalbari"],
    },
    "Bihar": {
        "type": "State", "code": "BR", "capital": "Patna", "population": 104099452, "total_districts": 38,
        "districts": ["Patna", "Gaya", "Bhagalpur", "Muzaffarpur", "Darbhanga", "Purnia", "Nalanda", "Rohtas", "Saran", "Vaishali", "Begusarai", "Katihar", "Samastipur", "East Champaran", "West Champaran", "Madhubani", "Siwan", "Bhojpur", "Munger", "Saharsa", "Aurangabad", "Nawada", "Buxar", "Jehanabad"],
    },
    "Chhattisgarh": {
        "type": "State", "code": "CG", "capital": "Raipur", "population": 25545198, "total_districts": 33,
        "districts": ["Raipur", "Bilaspur", "Durg", "Korba", "Raigarh", "Rajnandgaon", "Bastar (Jagdalpur)", "Surguja (Ambikapur)", "Dhamtari", "Janjgir-Champa", "Mahasamund", "Kanker", "Dantewada", "Kabirdham", "Balod", "Jashpur"],
    },
    "Goa": {
        "type": "State", "code": "GA", "capital": "Panaji", "population": 1458545, "total_districts": 3,
        "districts": ["North Goa", "South Goa", "Kushavati"],
    },
    "Gujarat": {
        "type": "State", "code": "GJ", "capital": "Gandhinagar", "population": 60439692, "total_districts": 34,
        "districts": ["Ahmedabad", "Surat", "Vadodara", "Rajkot", "Gandhinagar", "Bhavnagar", "Jamnagar", "Junagadh", "Kutch (Bhuj)", "Anand", "Mehsana", "Bharuch", "Navsari", "Valsad", "Kheda", "Morbi", "Banaskantha", "Sabarkantha", "Patan", "Porbandar", "Surendranagar", "Dahod"],
    },
    "Haryana": {
        "type": "State", "code": "HR", "capital": "Chandigarh", "population": 25351462, "total_districts": 23,
        "districts": ["Gurugram", "Faridabad", "Panchkula", "Ambala", "Karnal", "Panipat", "Sonipat", "Rohtak", "Hisar", "Kurukshetra", "Yamunanagar", "Rewari", "Sirsa", "Bhiwani", "Jhajjar", "Jind", "Kaithal", "Mahendragarh", "Palwal", "Fatehabad", "Nuh", "Charkhi Dadri"],
    },
    "Himachal Pradesh": {
        "type": "State", "code": "HP", "capital": "Shimla", "population": 6864602, "total_districts": 12,
        "districts": ["Shimla", "Kangra (Dharamshala)", "Mandi", "Solan", "Kullu", "Hamirpur", "Una", "Bilaspur", "Chamba", "Sirmaur", "Kinnaur", "Lahaul and Spiti"],
    },
    "Jharkhand": {
        "type": "State", "code": "JH", "capital": "Ranchi", "population": 32988134, "total_districts": 24,
        "districts": ["Ranchi", "East Singhbhum (Jamshedpur)", "Dhanbad", "Bokaro", "Hazaribagh", "Deoghar", "Giridih", "Palamu", "Dumka", "West Singhbhum", "Ramgarh", "Koderma", "Seraikela Kharsawan", "Gumla", "Lohardaga"],
    },
    "Karnataka": {
        "type": "State", "code": "KA", "capital": "Bengaluru", "population": 61095297, "total_districts": 31,
        "districts": ["Bengaluru Urban", "Bengaluru Rural", "Mysuru", "Dakshina Kannada (Mangaluru)", "Belagavi", "Dharwad (Hubballi)", "Kalaburagi", "Ballari", "Shivamogga", "Tumakuru", "Udupi", "Davanagere", "Vijayapura", "Hassan", "Mandya", "Raichur", "Bidar", "Kodagu", "Chikkamagaluru", "Kolar"],
    },
    "Kerala": {
        "type": "State", "code": "KL", "capital": "Thiruvananthapuram", "population": 33406061, "total_districts": 14,
        "districts": ["Thiruvananthapuram", "Ernakulam (Kochi)", "Kozhikode", "Thrissur", "Kollam", "Alappuzha", "Kottayam", "Palakkad", "Malappuram", "Kannur", "Kasaragod", "Pathanamthitta", "Idukki", "Wayanad"],
    },
    "Madhya Pradesh": {
        "type": "State", "code": "MP", "capital": "Bhopal", "population": 72626809, "total_districts": 55,
        "districts": ["Bhopal", "Indore", "Jabalpur", "Gwalior", "Ujjain", "Sagar", "Rewa", "Satna", "Dewas", "Ratlam", "Chhindwara", "Katni", "Singrauli", "Burhanpur", "Khandwa", "Morena", "Bhind", "Vidisha", "Guna", "Shivpuri", "Hoshangabad (Narmadapuram)", "Sehore"],
    },
    "Maharashtra": {
        "type": "State", "code": "MH", "capital": "Mumbai", "population": 112374333, "total_districts": 36,
        "districts": ["Mumbai City", "Mumbai Suburban", "Pune", "Thane", "Nagpur", "Nashik", "Chhatrapati Sambhajinagar (Aurangabad)", "Solapur", "Kolhapur", "Raigad", "Palghar", "Satara", "Sangli", "Ahmednagar", "Jalgaon", "Amravati", "Akola", "Latur", "Nanded", "Ratnagiri", "Sindhudurg", "Wardha", "Dhule"],
    },
    "Manipur": {
        "type": "State", "code": "MN", "capital": "Imphal", "population": 2570390, "total_districts": 16,
        "districts": ["Imphal West", "Imphal East", "Thoubal", "Bishnupur", "Churachandpur", "Ukhrul", "Senapati", "Tamenglong", "Chandel", "Kakching", "Kangpokpi"],
    },
    "Meghalaya": {
        "type": "State", "code": "ML", "capital": "Shillong", "population": 2966889, "total_districts": 12,
        "districts": ["East Khasi Hills (Shillong)", "West Garo Hills (Tura)", "Ri-Bhoi", "West Jaintia Hills", "East Garo Hills", "West Khasi Hills", "South West Khasi Hills", "North Garo Hills", "South Garo Hills"],
    },
    "Mizoram": {
        "type": "State", "code": "MZ", "capital": "Aizawl", "population": 1097206, "total_districts": 11,
        "districts": ["Aizawl", "Lunglei", "Champhai", "Kolasib", "Serchhip", "Lawngtlai", "Mamit", "Saiha", "Hnahthial", "Khawzawl", "Saitual"],
    },
    "Nagaland": {
        "type": "State", "code": "NL", "capital": "Kohima", "population": 1978502, "total_districts": 17,
        "districts": ["Kohima", "Dimapur", "Mokokchung", "Tuensang", "Mon", "Wokha", "Zunheboto", "Phek", "Peren", "Kiphire", "Longleng", "Chumoukedima", "Niuland"],
    },
    "Odisha": {
        "type": "State", "code": "OD", "capital": "Bhubaneswar", "population": 41974218, "total_districts": 30,
        "districts": ["Khordha (Bhubaneswar)", "Cuttack", "Puri", "Ganjam", "Sundargarh (Rourkela)", "Sambalpur", "Balasore", "Mayurbhanj", "Bhadrak", "Jajpur", "Kendrapara", "Koraput", "Angul", "Dhenkanal", "Jharsuguda", "Kalahandi", "Balangir"],
    },
    "Punjab": {
        "type": "State", "code": "PB", "capital": "Chandigarh", "population": 27743338, "total_districts": 23,
        "districts": ["Amritsar", "Ludhiana", "Jalandhar", "Patiala", "SAS Nagar (Mohali)", "Bathinda", "Pathankot", "Hoshiarpur", "Moga", "Ferozepur", "Sangrur", "Gurdaspur", "Kapurthala", "Rupnagar", "Barnala", "Faridkot", "Fatehgarh Sahib", "Fazilka", "Mansa", "Malerkotla", "SBS Nagar", "Sri Muktsar Sahib", "Tarn Taran"],
    },
    "Rajasthan": {
        "type": "State", "code": "RJ", "capital": "Jaipur", "population": 68548437, "total_districts": 41,
        "districts": ["Jaipur", "Jodhpur", "Udaipur", "Kota", "Ajmer", "Bikaner", "Alwar", "Bharatpur", "Sikar", "Pali", "Sri Ganganagar", "Bhilwara", "Chittorgarh", "Jaisalmer", "Barmer", "Nagaur", "Jhunjhunu", "Hanumangarh", "Tonk", "Sawai Madhopur", "Bundi", "Banswara"],
    },
    "Sikkim": {
        "type": "State", "code": "SK", "capital": "Gangtok", "population": 610577, "total_districts": 6,
        "districts": ["Gangtok", "Namchi", "Gyalshing", "Mangan", "Pakyong", "Soreng"],
    },
    "Tamil Nadu": {
        "type": "State", "code": "TN", "capital": "Chennai", "population": 72147030, "total_districts": 38,
        "districts": ["Chennai", "Coimbatore", "Madurai", "Tiruchirappalli", "Salem", "Tirunelveli", "Erode", "Vellore", "Thoothukudi", "Thanjavur", "Kancheepuram", "Tiruppur", "Chengalpattu", "Kanyakumari", "Dindigul", "Cuddalore", "Namakkal", "Karur", "Krishnagiri", "Nilgiris (Ooty)"],
    },
    "Telangana": {
        "type": "State", "code": "TS", "capital": "Hyderabad", "population": 35003674, "total_districts": 33,
        "districts": ["Hyderabad", "Rangareddy", "Medchal-Malkajgiri", "Warangal", "Hanumakonda", "Karimnagar", "Nizamabad", "Khammam", "Nalgonda", "Sangareddy", "Mahabubnagar", "Adilabad", "Siddipet", "Suryapet", "Mancherial"],
    },
    "Tripura": {
        "type": "State", "code": "TR", "capital": "Agartala", "population": 3673917, "total_districts": 8,
        "districts": ["West Tripura (Agartala)", "South Tripura", "North Tripura", "Dhalai", "Gomati", "Khowai", "Sepahijala", "Unakoti"],
    },
    "Uttar Pradesh": {
        "type": "State", "code": "UP", "capital": "Lucknow", "population": 199812341, "total_districts": 75,
        "districts": ["Lucknow", "Gautam Buddha Nagar (Noida)", "Ghaziabad", "Kanpur Nagar", "Varanasi", "Prayagraj", "Agra", "Meerut", "Gorakhpur", "Bareilly", "Aligarh", "Moradabad", "Saharanpur", "Jhansi", "Mathura", "Ayodhya", "Firozabad", "Muzaffarnagar", "Shahjahanpur", "Rampur", "Jaunpur", "Azamgarh", "Sitapur", "Unnao", "Barabanki"],
    },
    "Uttarakhand": {
        "type": "State", "code": "UK", "capital": "Dehradun", "population": 10086292, "total_districts": 13,
        "districts": ["Dehradun", "Haridwar", "Nainital", "Udham Singh Nagar", "Pauri Garhwal", "Tehri Garhwal", "Almora", "Chamoli", "Pithoragarh", "Rudraprayag", "Uttarkashi", "Bageshwar", "Champawat"],
    },
    "West Bengal": {
        "type": "State", "code": "WB", "capital": "Kolkata", "population": 91276115, "total_districts": 27,
        "districts": ["Kolkata", "North 24 Parganas", "South 24 Parganas", "Howrah", "Hooghly", "Darjeeling", "Jalpaiguri", "Paschim Bardhaman (Asansol)", "Purba Bardhaman", "Nadia", "Murshidabad", "Malda", "Paschim Medinipur", "Purba Medinipur", "Birbhum", "Bankura", "Cooch Behar", "Siliguri (Kalimpong)"],
    },

    # ==================== 8 UNION TERRITORIES ====================
    "Andaman and Nicobar Islands": {
        "type": "Union Territory", "code": "AN", "capital": "Sri Vijaya Puram (Port Blair)", "population": 380581, "total_districts": 3,
        "districts": ["South Andaman", "North and Middle Andaman", "Nicobar"],
    },
    "Chandigarh": {
        "type": "Union Territory", "code": "CH", "capital": "Chandigarh", "population": 1055450, "total_districts": 1,
        "districts": ["Chandigarh"],
    },
    "Dadra and Nagar Haveli and Daman and Diu": {
        "type": "Union Territory", "code": "DN", "capital": "Daman", "population": 586956, "total_districts": 3,
        "districts": ["Dadra and Nagar Haveli", "Daman", "Diu"],
    },
    "Delhi (NCT)": {
        "type": "Union Territory", "code": "DL", "capital": "New Delhi", "population": 16787941, "total_districts": 13,
        "districts": ["New Delhi", "Central Delhi", "North Delhi", "South Delhi", "East Delhi", "West Delhi", "North East Delhi", "North West Delhi", "South East Delhi", "South West Delhi", "Shahdara", "Old Delhi", "Outer North Delhi"],
    },
    "Jammu and Kashmir": {
        "type": "Union Territory", "code": "JK", "capital": "Srinagar / Jammu", "population": 12258093, "total_districts": 20,
        "districts": ["Srinagar", "Jammu", "Anantnag", "Baramulla", "Budgam", "Pulwama", "Kupwara", "Udhampur", "Kathua", "Rajouri", "Poonch", "Doda", "Kishtwar", "Ramban", "Reasi", "Samba", "Bandipora", "Ganderbal", "Kulgam", "Shopian"],
    },
    "Ladakh": {
        "type": "Union Territory", "code": "LA", "capital": "Leh", "population": 290492, "total_districts": 8,
        "districts": ["Leh", "Kargil", "Zanskar", "Drass", "Sham", "Nubra", "Changthang"],
    },
    "Lakshadweep": {
        "type": "Union Territory", "code": "LD", "capital": "Kavaratti", "population": 64473, "total_districts": 1,
        "districts": ["Lakshadweep (Kavaratti)"],
    },
    "Puducherry": {
        "type": "Union Territory", "code": "PY", "capital": "Puducherry", "population": 1247953, "total_districts": 4,
        "districts": ["Puducherry", "Karaikal", "Mahe", "Yanam"],
    },
}


def get_hierarchy_summary() -> dict:
    states = [k for k, v in INDIA_REGIONS.items() if v["type"] == "State"]
    uts = [k for k, v in INDIA_REGIONS.items() if v["type"] == "Union Territory"]
    total_pop = sum(v["population"] for v in INDIA_REGIONS.values())
    total_districts = sum(v["total_districts"] for v in INDIA_REGIONS.values())
    return {
        "total_states": len(states),
        "total_uts": len(uts),
        "total_regions": len(INDIA_REGIONS),
        "total_districts_india": total_districts,
        "total_population": total_pop,
        "states": sorted(states),
        "union_territories": sorted(uts),
        "regions": INDIA_REGIONS,
    }
