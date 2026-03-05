package com.bank.frontend.service;

import com.bank.frontend.model.AccountDto;
import com.bank.frontend.model.CustomerDto;
import com.bank.frontend.model.TransactionDto;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.stereotype.Service;
import org.springframework.web.reactive.function.client.WebClient;
import java.math.BigDecimal;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

@Service
public class BankingApiService {

    private static final Logger log = LoggerFactory.getLogger(BankingApiService.class);

    private final WebClient coreWebClient;
    private final WebClient transactionWebClient;

    public BankingApiService(@Qualifier("coreWebClient") WebClient coreWebClient,
                             @Qualifier("transactionWebClient") WebClient transactionWebClient) {
        this.coreWebClient = coreWebClient;
        this.transactionWebClient = transactionWebClient;
    }

    public CustomerDto createCustomer(CustomerDto dto) {
        return coreWebClient.post()
            .uri("/api/customers")
            .bodyValue(dto)
            .retrieve()
            .bodyToMono(CustomerDto.class)
            .block();
    }

    public List<CustomerDto> getAllCustomers() {
        return coreWebClient.get()
            .uri("/api/customers")
            .retrieve()
            .bodyToMono(new ParameterizedTypeReference<List<CustomerDto>>() {})
            .block();
    }

    public CustomerDto getCustomer(Long id) {
        return coreWebClient.get()
            .uri("/api/customers/{id}", id)
            .retrieve()
            .bodyToMono(CustomerDto.class)
            .block();
    }

    public AccountDto createAccount(Long customerId, String accountType) {
        Map<String, Object> request = new HashMap<>();
        request.put("customerId", customerId);
        request.put("accountType", accountType);
        return coreWebClient.post()
            .uri("/api/accounts")
            .bodyValue(request)
            .retrieve()
            .bodyToMono(AccountDto.class)
            .block();
    }

    public List<AccountDto> getAccountsByCustomer(Long customerId) {
        return coreWebClient.get()
            .uri("/api/accounts/customer/{id}", customerId)
            .retrieve()
            .bodyToMono(new ParameterizedTypeReference<List<AccountDto>>() {})
            .block();
    }

    public AccountDto getAccount(Long id) {
        return coreWebClient.get()
            .uri("/api/accounts/{id}", id)
            .retrieve()
            .bodyToMono(AccountDto.class)
            .block();
    }

    public TransactionDto deposit(Long accountId, BigDecimal amount, String description) {
        Map<String, Object> req = new HashMap<>();
        req.put("accountId", accountId);
        req.put("amount", amount);
        req.put("description", description);
        return transactionWebClient.post()
            .uri("/api/transactions/deposit")
            .bodyValue(req)
            .retrieve()
            .bodyToMono(TransactionDto.class)
            .block();
    }

    public TransactionDto withdraw(Long accountId, BigDecimal amount, String description) {
        Map<String, Object> req = new HashMap<>();
        req.put("accountId", accountId);
        req.put("amount", amount);
        req.put("description", description);
        return transactionWebClient.post()
            .uri("/api/transactions/withdraw")
            .bodyValue(req)
            .retrieve()
            .bodyToMono(TransactionDto.class)
            .block();
    }

    public TransactionDto transfer(Long fromId, Long toId,
                                   BigDecimal amount, String description) {
        Map<String, Object> req = new HashMap<>();
        req.put("fromAccountId", fromId);
        req.put("toAccountId", toId);
        req.put("amount", amount);
        req.put("description", description);
        return transactionWebClient.post()
            .uri("/api/transactions/transfer")
            .bodyValue(req)
            .retrieve()
            .bodyToMono(TransactionDto.class)
            .block();
    }

    public List<TransactionDto> getTransactionsByAccount(Long accountId) {
        return transactionWebClient.get()
            .uri("/api/transactions/account/{id}", accountId)
            .retrieve()
            .bodyToMono(new ParameterizedTypeReference<List<TransactionDto>>() {})
            .block();
    }
}
