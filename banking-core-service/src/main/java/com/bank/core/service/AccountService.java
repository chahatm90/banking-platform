package com.bank.core.service;

import com.bank.core.exception.InsufficientFundsException;
import com.bank.core.exception.ResourceNotFoundException;
import com.bank.core.model.Account;
import com.bank.core.model.Customer;
import com.bank.core.repository.AccountRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import java.math.BigDecimal;
import java.util.List;
import java.util.UUID;

@Service
@Transactional
public class AccountService {

    private static final Logger log = LoggerFactory.getLogger(AccountService.class);

    private final AccountRepository accountRepository;
    private final CustomerService customerService;

    public AccountService(AccountRepository accountRepository,
                          CustomerService customerService) {
        this.accountRepository = accountRepository;
        this.customerService = customerService;
    }

    public Account createAccount(Long customerId, Account.AccountType accountType) {
        log.info("Creating {} account for customer id: {}", accountType, customerId);
        Customer customer = customerService.getCustomer(customerId);

        Account account = Account.builder()
            .accountNumber(generateAccountNumber())
            .accountType(accountType)
            .balance(BigDecimal.ZERO)
            .status(Account.AccountStatus.ACTIVE)
            .customer(customer)
            .build();

        Account saved = accountRepository.save(account);
        log.info("Account created: {} for customer: {}", saved.getAccountNumber(), customerId);
        return saved;
    }

    @Transactional(readOnly = true)
    public Account getAccount(Long id) {
        return accountRepository.findById(id)
            .orElseThrow(() -> new ResourceNotFoundException(
                "Account not found with id: " + id));
    }

    @Transactional(readOnly = true)
    public BigDecimal getBalance(Long id) {
        return accountRepository.findBalanceById(id)
            .orElseThrow(() -> new ResourceNotFoundException(
                "Account not found with id: " + id));
    }

    @Transactional(readOnly = true)
    public List<Account> getAccountsByCustomer(Long customerId) {
        customerService.getCustomer(customerId);
        return accountRepository.findByCustomerId(customerId);
    }

    public void updateBalance(Long id, BigDecimal amount) {
        Account account = getAccount(id);
        BigDecimal newBalance = account.getBalance().add(amount);
        if (newBalance.compareTo(BigDecimal.ZERO) < 0) {
            throw new InsufficientFundsException(
                "Insufficient funds in account: " + id);
        }
        account.setBalance(newBalance);
        accountRepository.save(account);
    }

    private String generateAccountNumber() {
        return "BANK" + UUID.randomUUID()
            .toString().replace("-", "").substring(0, 12).toUpperCase();
    }
}
