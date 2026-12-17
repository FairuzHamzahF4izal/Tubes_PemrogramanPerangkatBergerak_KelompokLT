import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

import '../models/order_model.dart';

final String baseUrl = kIsWeb
    ? 'http://localhost:5000/api'
    : 'http://10.0.2.2:5000/api';

const _headers = {'Content-Type': 'application/json'};

class ApiService {
  static Future<void> createOrder(OrderModel order) async {
    final response = await http.post(
      Uri.parse('$baseUrl/orders'),
      headers: _headers,
      body: jsonEncode({
        'id': order.id,
        'customer_name': order.customer.name,
        'customer_phone': order.customer.phone,
        'customer_address': order.customer.address,
        'note': order.checkout.note,
        'items': [
          for (final item in order.checkout.items)
            {
              'name': item.food.name,
              'quantity': item.quantity,
              'price': item.unitPrice,
              'note': item.note,
            },
        ],
        'total': order.checkout.total,
        'payment_method': order.payment.method.name,
        'payment_status': order.payment.status.name,
      }),
    );
    _check(response, 201);
  }

  static Future<List<Map<String, dynamic>>> getOrders() async {
    final response = await http.get(Uri.parse('$baseUrl/orders'));
    _check(response, 200);
    return List<Map<String, dynamic>>.from(jsonDecode(response.body));
  }

  static Future<void> updateOrder(
    String id, {
    String? status,
    String? paymentStatus,
  }) async {
    final response = await http.put(
      Uri.parse('$baseUrl/orders/$id'),
      headers: _headers,
      body: jsonEncode({
        if (status != null) 'status': status,
        if (paymentStatus != null) 'payment_status': paymentStatus,
      }),
    );
    _check(response, 200);
  }

  static Future<void> deleteOrder(String id) async {
    final response = await http.delete(Uri.parse('$baseUrl/orders/$id'));
    _check(response, 204);
  }

  static void _check(http.Response response, int expected) {
    if (response.statusCode != expected) {
      throw Exception('Server ${response.statusCode}: ${response.body}');
    }
  }
}
