package com.bank.core.service;

import com.bank.core.exception.DuplicateResourceException;
import com.bank.core.exception.ResourceNotFoundException;
import com.bank.core.model.Customer;
import com.bank.core.repository.CustomerRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import java.util.List;

@Service
@Transactional
public class CustomerService {

    private static final Logger log = LoggerFactory.getLogger(CustomerService.class);

    private final CustomerRepository customerRepository;

    public CustomerService(CustomerRepository customerRepository) {
        this.customerRepository = customerRepository;
    }

    public Customer createCustomer(Customer customer) {
        log.info("Creating customer with email: {}", customer.getEmail());
        if (customerRepository.existsByEmail(customer.getEmail())) {
            throw new DuplicateResourceException(
                "Customer with email already exists: " + customer.getEmail());
        }
        Customer saved = customerRepository.save(customer);
        log.info("Customer created with id: {}", saved.getId());
        return saved;
    }

    @Transactional(readOnly = true)
    public Customer getCustomer(Long id) {
        return customerRepository.findById(id)
            .orElseThrow(() -> new ResourceNotFoundException(
                "Customer not found with id: " + id));
    }

    @Transactional(readOnly = true)
    public List<Customer> getAllCustomers() {
        return customerRepository.findAll();
    }
}
